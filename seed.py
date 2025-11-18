from app import app, db, Todo
from faker import Faker

fake = Faker()

with app.app_context():

    # Step 1: Delete all existing rows
    db.session.query(Todo).delete()
    db.session.commit()
    print("✔️ All old records deleted!")

    # Step 2: Reset AUTO_INCREMENT (only needed for MySQL)
    try:
        db.session.execute("ALTER TABLE todo AUTO_INCREMENT = 1")
        db.session.commit()
        print("✔️ AUTO_INCREMENT reset!")
    except Exception as e:
        print("⚠️ AUTO_INCREMENT reset skipped (Not MySQL DB).")

    # Step 3: Insert new fake records
    todos = []
    for _ in range(50):
        todo = Todo(title=fake.sentence(nb_words=3), desc=fake.text(max_nb_chars=100), completed=0)
        todos.append(todo)

    db.session.bulk_save_objects(todos)
    db.session.commit()

    print("🎉 50 Fake Todo items inserted successfully!")
