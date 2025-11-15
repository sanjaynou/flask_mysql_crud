from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///todo.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# Model


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.String(500), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.now)

    with app.app_context():
        db.create_all()

    def __repr__(self):
        return f"<Todo {self.id} - {self.title}>"


@app.route("/")
def index():
    return render_template("index.html")
    # return "<p>Hello, World!</p>"


@app.route("/list")
def list():
    todos = Todo.query.order_by(Todo.date_created.desc()).all()
    return render_template("list.html", todos=todos)
    # return "<p>This Products Page!</p>"


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        title = request.form.get("title")
        desc = request.form["desc"]

        todo = Todo(title=title, desc=desc)
        db.session.add(todo)
        db.session.commit()
        return redirect("/list")

    return render_template("add.html")


@app.route("/edit/<int:id>", methods=["POST", "GET"])
def edit(id):
    todo = Todo.query.get_or_404(id)

    if request.method == "POST":
        todo.title = request.form.get("title")
        todo.desc = request.form["desc"]
        db.session.commit()
        return redirect("/list")
    return render_template("edit.html", todo=todo)
@app.route("/update/<int:id>", methods=["POST","GET"])
def update(id):
    todo = Todo.query.get_or_404(id)
    if request.method == "POST":
        todo.title = request.form.get("title")
        todo.desc = request.form["desc"]
        db.session.commit()
        return redirect("/list")

@app.route("/delete/<int:id>")
def delete(id):
    todo = Todo.query.get_or_404(id)
    db.session.delete(todo)
    db.session.commit()
    return redirect("/list")


if __name__ == "__main__":
    app.run(debug=True, port=8000)
