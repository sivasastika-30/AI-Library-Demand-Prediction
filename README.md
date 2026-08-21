# AI-Based Library Book Demand Prediction

A Flask + HTML + SQLite + Machine Learning website for predicting library book demand.

## Demo login
- Student: `student` / `student123`
- Librarian: `librarian` / `librarian123`

## Run locally

```bash
python -m pip install -r requirements.txt
python app.py
```

Open: http://127.0.0.1:5000

## Render deployment

1. Upload this project to GitHub.
2. Create a new Web Service in Render.
3. Connect the GitHub repository.
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `gunicorn app:app`

For a production deployment, use PostgreSQL instead of SQLite because Render's local filesystem is not persistent across deployments/restarts.
