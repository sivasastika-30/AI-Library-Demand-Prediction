from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os
from datetime import datetime
from ml_model import predict_demand

app = Flask(__name__)
app.secret_key = "library-ai-secret-key"
DB = os.path.join(os.path.dirname(__file__), "library.db")

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        category TEXT NOT NULL,
        copies INTEGER NOT NULL,
        borrowings INTEGER NOT NULL,
        previous_demand INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS borrowings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        borrow_date TEXT NOT NULL,
        return_date TEXT,
        FOREIGN KEY(book_id) REFERENCES books(id)
    );
    CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL,
        predicted_demand TEXT NOT NULL,
        recommended_copies INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(book_id) REFERENCES books(id)
    );
    """)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.executemany("INSERT INTO users(username,password,role) VALUES(?,?,?)", [
            ("student", "student123", "student"),
            ("librarian", "librarian123", "librarian")
        ])
    if conn.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
        conn.executemany("""INSERT INTO books
        (title,author,category,copies,borrowings,previous_demand)
        VALUES(?,?,?,?,?,?)""", [
            ("Python Programming","Mark Lutz","Programming",5,32,28),
            ("Data Science Handbook","Jake VanderPlas","Data Science",3,24,21),
            ("Artificial Intelligence","Stuart Russell","AI",4,38,35),
            ("Database Systems","Raghu Ramakrishnan","Database",6,18,20),
            ("Computer Networks","Andrew S. Tanenbaum","Networking",4,12,15)
        ])
    conn.commit()
    conn.close()

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=? AND role=?",
                            (username,password,role)).fetchone()
        conn.close()
        if user:
            session["username"] = username
            session["role"] = role
            return redirect(url_for("dashboard"))
        flash("Invalid username, password or role.")
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("login"))
    if session["role"] == "student":
        return redirect(url_for("student"))
    return redirect(url_for("librarian"))

@app.route("/student")
def student():
    if session.get("role") != "student":
        return redirect(url_for("login"))
    conn = get_db()
    books = conn.execute("SELECT * FROM books").fetchall()
    my = conn.execute("""SELECT borrowings.*, books.title FROM borrowings
                         JOIN books ON books.id=borrowings.book_id
                         WHERE student=? ORDER BY borrowings.id DESC""",
                      (session["username"],)).fetchall()
    conn.close()
    return render_template("student.html", books=books, my=my)

@app.route("/borrow/<int:book_id>", methods=["POST"])
def borrow(book_id):
    if session.get("role") != "student":
        return redirect(url_for("login"))
    conn = get_db()
    book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    if book and book["copies"] > 0:
        conn.execute("INSERT INTO borrowings(student,book_id,borrow_date) VALUES(?,?,?)",
                     (session["username"], book_id, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.execute("UPDATE books SET copies=copies-1, borrowings=borrowings+1 WHERE id=?", (book_id,))
        conn.commit()
        flash("Book borrowed successfully.")
    else:
        flash("Book is currently unavailable.")
    conn.close()
    return redirect(url_for("student"))

@app.route("/librarian")
def librarian():
    if session.get("role") != "librarian":
        return redirect(url_for("login"))
    conn = get_db()
    books = conn.execute("SELECT * FROM books").fetchall()
    borrowings = conn.execute("""SELECT borrowings.*, books.title FROM borrowings
                                 JOIN books ON books.id=borrowings.book_id
                                 ORDER BY borrowings.id DESC""").fetchall()
    predictions = conn.execute("""SELECT predictions.*, books.title FROM predictions
                                   JOIN books ON books.id=predictions.book_id
                                   ORDER BY predictions.id DESC""").fetchall()
    conn.close()
    return render_template("librarian.html", books=books, borrowings=borrowings, predictions=predictions)

@app.route("/add_book", methods=["POST"])
def add_book():
    if session.get("role") != "librarian":
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("""INSERT INTO books(title,author,category,copies,borrowings,previous_demand)
                    VALUES(?,?,?,?,?,?)""",
                 (request.form["title"], request.form["author"], request.form["category"],
                  int(request.form["copies"]), int(request.form["borrowings"]),
                  int(request.form["previous_demand"])))
    conn.commit()
    conn.close()
    flash("Book added successfully.")
    return redirect(url_for("librarian"))

@app.route("/predict/<int:book_id>", methods=["POST"])
def predict(book_id):
    if session.get("role") != "librarian":
        return redirect(url_for("login"))
    conn = get_db()
    book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    demand, recommended = predict_demand(book["copies"], book["borrowings"], book["previous_demand"])
    conn.execute("""INSERT INTO predictions(book_id,predicted_demand,recommended_copies,created_at)
                    VALUES(?,?,?,?)""",
                 (book_id, demand, recommended, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()
    flash(f"AI prediction: {demand} demand. Recommended copies: {recommended}.")
    return redirect(url_for("librarian"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

init_db()
if __name__ == "__main__":
    app.run(debug=True)
