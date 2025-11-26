from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# ----- Настройки БД -----
# файл kassandra.db будет лежать рядом с app.py
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///kassandra.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ----- Модели БД -----
class Prisoner(db.Model):
    """
    Таблица заключённых.
    Потом сюда добавим нужные поля под твой PDF (ФИО, номер дела и т.д.)
    """
    id = db.Column(db.Integer, primary_key=True)

    last_name = db.Column(db.String(100), nullable=False)   # Фамилия
    first_name = db.Column(db.String(100), nullable=False)  # Имя
    middle_name = db.Column(db.String(100))                 # Отчество (можно пустым)

    personal_number = db.Column(db.String(50))              # Личный/учётный номер
    birth_date = db.Column(db.String(10))                   # Дата рождения как текст (пока так)
    # здесь потом расширим под твои реальные поля


@app.route("/")
def index():
    # пока просто заглушка
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
