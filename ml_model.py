from sklearn.tree import DecisionTreeClassifier

# Small demo training dataset for the project.
X = [
    [1, 5, 4], [2, 8, 7], [3, 12, 10], [4, 18, 15],
    [5, 25, 22], [6, 30, 28], [2, 20, 18], [3, 28, 25],
    [5, 10, 12], [8, 8, 10], [7, 15, 16], [10, 5, 8]
]
y = ["LOW","LOW","MEDIUM","MEDIUM","HIGH","HIGH","HIGH","HIGH",
     "MEDIUM","LOW","MEDIUM","LOW"]

model = DecisionTreeClassifier(random_state=42, max_depth=4)
model.fit(X, y)

def predict_demand(copies, borrowings, previous_demand):
    demand = model.predict([[copies, borrowings, previous_demand]])[0]
    if demand == "HIGH":
        recommended = max(copies + 3, 5)
    elif demand == "MEDIUM":
        recommended = max(copies + 1, 3)
    else:
        recommended = max(copies, 2)
    return demand, recommended
