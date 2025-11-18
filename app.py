from flask import Flask, render_template, request, redirect, flash, send_file, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pandas as pd
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import xlsxwriter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)
app.secret_key = "your_super_secret_key_123"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///todo.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# Model


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.String(500), nullable=False)
    completed = db.Column(db.Boolean, default=False)
    date_created = db.Column(db.DateTime, default=datetime.now)

    with app.app_context():
        db.create_all()

    def __repr__(self):
        return f"<Todo {self.id} - {self.title}>"


# Global


@app.context_processor
def inject_now():
    return {"now": datetime.now}


@app.route("/")
def index():
    return render_template("index.html")
    # return "<p>Hello, World!</p>"


@app.route("/list")
def list():
    """page = request.args.get('page', 1, type=int)
    todos = Todo.query.order_by(Todo.date_created.desc()).paginate(
        page=page,
        per_page=10
    )
    return render_template("list.html", todos=todos)"""
    # return "<p>This Products Page!</p>"

    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "", type=str)
    sort = request.args.get("sort", "newest", type=str)

    # Base query
    query = Todo.query

    # Search Filter
    if search:
        query = query.filter(
            Todo.title.like(f"%{search}%") | Todo.desc.like(f"%{search}%")
        )

    # Sorting Logic
    if sort == "newest":
        query = query.order_by(Todo.date_created.desc())
    elif sort == "oldest":
        query = query.order_by(Todo.date_created.asc())
    elif sort == "asc":
        query = query.order_by(Todo.title.asc())
    elif sort == "desc":
        query = query.order_by(Todo.title.desc())

    todos = query.paginate(page=page, per_page=5)

    return render_template("list.html", todos=todos, search=search, sort=sort)


@app.route("/toggle/<int:id>")
def toggle(id):
    """todo = Todo.query.get_or_404(id)
    todo.completed = not todo.completed  # Toggle status
    db.session.commit()

    flash("Task status updated!", "success")
    return redirect(url_for("list"))"""

    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "")
    sort = request.args.get("sort", "newest")

    todo = Todo.query.get_or_404(id)
    todo.completed = not todo.completed
    db.session.commit()

    flash("Task updated!", "success")

    return redirect(url_for("list", page=page, search=search, sort=sort))


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        title = request.form.get("title")
        desc = request.form["desc"]

        todo = Todo(title=title, desc=desc)
        db.session.add(todo)
        db.session.commit()

        flash("Todo added successfully!", "success")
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


@app.route("/update/<int:id>", methods=["POST", "GET"])
def update(id):
    todo = Todo.query.get_or_404(id)
    if request.method == "POST":
        todo.title = request.form.get("title")
        todo.desc = request.form["desc"]
        db.session.commit()
        flash("Todo updated successfully!", "success")
        return redirect("/list")


@app.route("/delete/<int:id>")
def delete(id):
    todo = Todo.query.get_or_404(id)
    db.session.delete(todo)
    db.session.commit()
    return redirect("/list")


@app.route("/export-excel")
def export_excel():
    """todos = Todo.query.all()
    data = [
        {
            "ID": todo.id,
            "Title": todo.title,
            "Description": todo.desc,
            "Completed": "✔️ Completed" if todo.completed else "❌ Pending",
            "Created On": todo.date_created.strftime("%d-%m-%Y %I:%M %p"),
        }
        for todo in todos
    ]

    df = pd.DataFrame(data)

    file_path = "todos.xlsx"
    df.to_excel(file_path, index=False)

    return send_file(file_path, as_attachment=True)"""

    todos = Todo.query.order_by(Todo.id).all()

    data = [
        {
            "ID": todo.id,
            "Title": todo.title,
            "Description": todo.desc,
            "Completed": "✔️ Yes" if todo.completed else "❌ No",
            "Created On": todo.date_created.strftime("%d-%m-%Y %I:%M %p"),
        }
        for todo in todos
    ]

    df = pd.DataFrame(data)

    file_path = "todos.xlsx"

    # Use XlsxWriter for formatting
    with pd.ExcelWriter(file_path, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Todos", index=False)

        workbook = writer.book
        worksheet = writer.sheets["Todos"]

        # --- Formatting styles ---
        header_format = workbook.add_format(
            {
                "bold": True,
                "bg_color": "#2E86C1",
                "font_color": "white",
                "border": 1,
                "align": "center",
            }
        )

        cell_format = workbook.add_format(
            {"border": 1, "align": "left", "valign": "top"}
        )

        completed_format = workbook.add_format(
            {"border": 1, "bg_color": "#ABEBC6", "align": "center"}
        )

        pending_format = workbook.add_format(
            {"border": 1, "bg_color": "#F5B7B1", "align": "center"}
        )

        # Apply header format
        for col_num, column_title in enumerate(df.columns):
            worksheet.write(0, col_num, column_title, header_format)
            # worksheet.set_column(col_num, col_num, 20)  # Auto width
            worksheet.set_column(0, 0, 8)  # ID
            worksheet.set_column(1, 1, 25)  # Title
            worksheet.set_column(2, 2, 80)  # Description
            worksheet.set_column(3, 3, 15)  # Completed
            worksheet.set_column(4, 4, 20)  # Created Date

        # Apply cell formatting row by row
        for row_index, todo in enumerate(data, start=1):
            for col_index, value in enumerate(todo.values()):

                # Apply special color formatting for completed column
                if col_index == 3:  # Completed Column
                    fmt = completed_format if value.startswith("✔") else pending_format
                    worksheet.write(row_index, col_index, value, fmt)
                else:
                    worksheet.write(row_index, col_index, value, cell_format)

    return send_file(file_path, as_attachment=True)


@app.route("/export-pdf")
def export_pdf():
    """file_path = "todos.pdf"
    todos = Todo.query.all()

    c = canvas.Canvas(file_path, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 14)
    c.drawString(30, height - 40, "Todo Report")

    c.setFont("Helvetica", 10)
    y = height - 80

    for todo in todos:
        text = f"{todo.id}. {todo.title} - {todo.desc} ({todo.date_created.strftime('%d-%m-%Y %I:%M %p')})"
        c.drawString(30, y, text)
        y -= 15

        if y < 50:  # new page if space ends
            c.showPage()
            y = height - 50

    c.save()

    return send_file(file_path, as_attachment=True)"""

    todos = Todo.query.order_by(Todo.id.asc()).all()
    file_path = "todos.pdf"

    # PDF document setup
    pdf = SimpleDocTemplate(file_path, pagesize=letter)
    styles = getSampleStyleSheet()
    styleN = styles["BodyText"]

    # Table headers
    data = [["ID", "Title", "Description", "Created On", "Completed"]]

    # Add data rows
    for todo in todos:
        completed = "Yes" if todo.completed else "No"
        status_color = colors.green if todo.completed else colors.red

        data.append(
            [
                todo.id,
                Paragraph(todo.title, styleN),
                Paragraph(todo.desc, styleN),
                todo.date_created.strftime("%d-%m-%Y %I:%M %p"),
                Paragraph(f"<font color='{status_color}'>{completed}</font>", styleN),
            ]
        )

    # Create table
    table = Table(data, colWidths=[30, 120, 200, 110, 70])

    # Table styling
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F81BD")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 11),
                # Borders
                ("BOX", (0, 0), (-1, -1), 1, colors.black),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                # Alignment rules
                ("ALIGN", (0, 0), (0, -1), "CENTER"),  # ID column center
                ("ALIGN", (4, 0), (4, -1), "CENTER"),  # Status column center
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                # Padding
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    elements = []
    elements.append(Paragraph("<b>Todo Report</b>", styles["Title"]))
    elements.append(table)

    pdf.build(elements)

    return send_file(file_path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=8000)
