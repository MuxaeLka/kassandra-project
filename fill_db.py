# fill_db.py
from models import create_app, db
from datetime import datetime
import random

app, Convict, RiskAssessment, Movement = create_app()

criminals = [
    ("Аббасов", "Руслан", "Рабелович", "28.03.1988"),
    ("Абдуллаев", "Андрей", "Игоревич", "04.07.1986"),
    ("Айвазов", "Владимир", "Николаевич", "30.03.1988"),
    ("Айрапетян", "Алексей", "Геннадьевич", "17.04.1975"),
    ("Алиев", "Ислам", "Имамович", None),
    ("Амиров", "Сергей", "Алексеевич", "26.03.1980"),
    ("Бондарев", "Илья", "Игоревич", "15.12.1994"),
    ("Бирюков", "Олег", "Владимирович", "28.01.1990"),
    ("Баранов", "Павел", "Сергеевич", "20.12.1991"),
    ("Виридов", "Денис", "Александрович", "19.05.1985"),
    ("Гришин", "Игорь", "Владимирович", "03.05.1990"),
    ("Соколов", "Артем", "Андреевич", "11.11.1984"),
    ("Поляков", "Сергей", "Максимович", "12.03.1983"),
    ("Пахомов", "Иван", "Сергеевич", "24.02.1988"),
    ("Шаров", "Виталий", "Александрович", "18.05.1989"),
]


def to_date(d):
    if not d:
        return None
    return datetime.strptime(d, "%d.%m.%Y").date()


with app.app_context():
    for last, first, patr, dob in criminals:
        c = Convict(
            last_name=last,
            first_name=first,
            patronymic=patr,
            birth_date=to_date(dob),
            sex=random.choice(["Ч", "Ж"]),
            region=random.choice(["Київська", "Львівська", "Одеська", "Харківська"]),
            facility=f"ВК №{random.randint(1,150)}",
            case_number=f"{random.randint(100,999)}/{random.randint(10,99)}"
        )
        db.session.add(c)

    db.session.commit()
    print("✔ 15 заключённых добавлено в convicts!")
