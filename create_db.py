# create_db.py
from models import create_app, db

# создаём приложение и доступ к моделям
app, Convict, RiskAssessment, Movement, MovementDocument = create_app()

with app.app_context():
    db.create_all()
    print("✔ База данных и все таблицы успешно созданы!")
