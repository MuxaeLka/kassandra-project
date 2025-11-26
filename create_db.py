from app import app, db

# отдельный скрипт, который один раз создаст все таблицы в kassandra.db
with app.app_context():
    db.create_all()
    print("База данных kassandra.db создана (или уже существовала).")
