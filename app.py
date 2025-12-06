import sys
import os
import json
from flask import render_template, request, abort, redirect, url_for, send_from_directory
from datetime import datetime

from models import create_app, db

# --- директории, совместимые и с обычным запуском, и с .exe ---

if getattr(sys, "frozen", False):
    # при сборке в exe PyInstaller кладёт файлы во временную папку
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DATA_FOLDER = os.path.join(BASE_DIR, "data")
TESTS_FOLDER = os.path.join(DATA_FOLDER, "tests_data")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TESTS_FOLDER, exist_ok=True)

# создаём Flask-приложение и модели
app, Convict, RiskAssessment, Movement, MovementDocument = create_app()
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def load_test_sections(prefix: str = "section", max_sections: int = 4):
    """
    Читает JSON-файлы section1.json ... section4.json из папки data/tests_data
    и возвращает список словарей с вопросами.
    """
    sections = []
    for i in range(1, max_sections + 1):
        path = os.path.join(TESTS_FOLDER, f"{prefix}{i}.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                sections.append(json.load(f))
    return sections




@app.route("/", methods=["GET"])
def index():
    """
    Главная страница: форма поиска + таблица с результатами.
    Фильтруем по тем полям, которые реально есть в модели Convict.
    """
    filters = {
        "last_name": request.args.get("last_name", "").strip(),
        "first_name": request.args.get("first_name", "").strip(),
        "patronymic": request.args.get("patronymic", "").strip(),
        "birth_date": request.args.get("birth_date", "").strip(),   # пока не используем
        "sex": request.args.get("sex", "").strip(),
        "region": request.args.get("region", "").strip(),
        "facility": request.args.get("facility", "").strip(),
        "case_number": request.args.get("case_number", "").strip(),
        "id_code": request.args.get("id_code", "").strip(),
        "status": request.args.get("status", "").strip(),
        # чекбоксы пока ни на что не влияют – просто пробрасываем в шаблон
        "include_prev_names": request.args.get("include_prev_names") == "on",
        "only_current_facility": request.args.get("only_current_facility") == "on",
    }

    # базовый запрос
    query = Convict.query

    if filters["last_name"]:
        query = query.filter(Convict.last_name.ilike(filters["last_name"] + "%"))

    if filters["first_name"]:
        query = query.filter(Convict.first_name.ilike(filters["first_name"] + "%"))

    if filters["patronymic"]:
        query = query.filter(Convict.patronymic.ilike(filters["patronymic"] + "%"))

    if filters["sex"]:
        query = query.filter(Convict.sex == filters["sex"])

    if filters["region"]:
        query = query.filter(Convict.region == filters["region"])

    if filters["facility"]:
        query = query.filter(Convict.facility == filters["facility"])

    if filters["case_number"]:
        query = query.filter(Convict.case_number.ilike(filters["case_number"] + "%"))

    if filters["id_code"]:
        query = query.filter(Convict.id_code.ilike(filters["id_code"] + "%"))

    if filters["status"]:
        query = query.filter(Convict.status == filters["status"])

    prisoners = query.order_by(Convict.last_name, Convict.first_name).all()

    return render_template(
        "index.html",
        prisoners=prisoners,
        filters=filters,
    )


@app.route("/convict/<int:convict_id>/view", methods=["GET", "POST"])
def view_convict(convict_id: int):
    """
    Страница карточки засудженого + створення та перегляд переміщень.
    """
    convict = Convict.query.get_or_404(convict_id)

    # === Обработка формы добавления перемещения ===
    if request.method == "POST":
        facility = request.form.get("facility")
        date_str = request.form.get("move_date")
        reason = request.form.get("reason")
        move_type = request.form.get("move_type")

    # Якщо це "Виїзд" – змушуємо використовувати поточну установу засудженого.
    # Ігноруємо те, що вибрано в списку "Установа".
        if move_type == "Виїзд":
             facility = convict.facility

        # Парсим дату
        move_date = None
        if date_str:
            try:
                move_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                move_date = None

        if facility and move_date and reason and move_type:

            # Старая поточна установа
            old_facility = convict.facility

            # Кодируем тип + причину в comment
            comment = f"{move_type}|{reason}"

            movement = Movement(
                convict_id=convict.id,
                from_facility=old_facility,
                to_facility=facility,
                start_date=move_date,
                comment=comment
            )

            # ОБНОВЛЯЕМ поточне місцезнаходження засудженого
            convict.facility = facility

            db.session.add(movement)
            db.session.commit()

        return redirect(url_for("view_convict", convict_id=convict.id))


    # === GET-запрос: показываем страницу ===

    # Все перемещения этого заключённого (по дате возрастания)
    movements = (
        Movement.query
        .filter_by(convict_id=convict.id)
        .order_by(Movement.start_date.asc(), Movement.id.asc())
        .all()
    )

    # Определяем, какой тип перемещения должен быть следующий
    # (чередуем Прибуття / Виїзд)
    last_type = None
    if movements:
        last_comment = movements[-1].comment or ""
        last_type = last_comment.split("|", 1)[0] if last_comment else None

    if last_type == "Прибуття":
        next_move_type = "Виїзд"
    else:
        # Если ещё нет перемещений или последний был "Виїзд" / что-то ещё
        next_move_type = "Прибуття"

    # Список учреждений для выпадающего списка:
    # берём все уникальные facility из convicts + уже записанные перемещения
    facility_set = set()

    # Текущая установа самого засудженого
    if convict.facility:
        facility_set.add(convict.facility)

    # Установы из всех засуджених (чтоб было побольше вариантов)
    all_convicts = Convict.query.all()
    for c in all_convicts:
        if c.facility:
            facility_set.add(c.facility)

    # Установы из перемещений
    for m in movements:
        if m.to_facility:
            facility_set.add(m.to_facility)
        if m.from_facility:
            facility_set.add(m.from_facility)

    facility_choices = sorted(facility_set)

    # Список причин (пока фиксированный)
    reason_choices = [
        "Первинне прибуття",
        "Планове переведення",
        "Етапування до іншої установи",
        "Лікування / медичні показання",
        "Повернення з іншої установи",
        "Інше",
    ]

    return render_template(
        "convict_view.html",
        convict=convict,
        movements=movements,
        facility_choices=facility_choices,
        reason_choices=reason_choices,
        next_move_type=next_move_type,
    )

@app.route("/movement/<int:movement_id>/upload", methods=["POST"])
def upload_movement_doc(movement_id: int):
    movement = Movement.query.get_or_404(movement_id)

    file = request.files.get("file")
    note = request.form.get("note", "").strip()

    if not file or file.filename == "":
        return redirect(url_for("view_convict", convict_id=movement.convict_id))

    # немного защищаемся от странных имён
    original_name = file.filename
    ext = os.path.splitext(original_name)[1]
    stored_name = f"m{movement.id}_{int(datetime.utcnow().timestamp())}{ext}"

    save_path = os.path.join(app.config["UPLOAD_FOLDER"], stored_name)
    file.save(save_path)

    doc = MovementDocument(
        movement_id=movement.id,
        filename=original_name,
        stored_name=stored_name,
        note=note or None,
    )
    db.session.add(doc)
    db.session.commit()

    return redirect(url_for("view_convict", convict_id=movement.convict_id))


@app.route("/movement_doc/<int:doc_id>")
def download_movement_doc(doc_id: int):
    doc = MovementDocument.query.get_or_404(doc_id)
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        doc.stored_name,
        as_attachment=True,
        download_name=doc.filename,
    )
@app.route("/movement_doc/<int:doc_id>/delete")
def delete_movement_doc(doc_id: int):
    doc = MovementDocument.query.get_or_404(doc_id)

    convict_id = doc.movement.convict_id  # чтобы знать, куда возвращать

    # Путь к файлу на диске
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], doc.stored_name)

    # Пытаемся удалить файл, если он существует
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except OSError:
        # Можно залогировать, но приложение пусть не падает
        pass

    # Удаляем запись из базы
    db.session.delete(doc)
    db.session.commit()

    return redirect(url_for("view_convict", convict_id=convict_id))
@app.route("/convict/<int:convict_id>/edit", methods=["GET", "POST"])
def edit_convict(convict_id: int):
    convict = Convict.query.get_or_404(convict_id)

    if request.method == "POST":
        convict.last_name = request.form.get("last_name") or None
        convict.first_name = request.form.get("first_name") or None
        convict.patronymic = request.form.get("patronymic") or None

        birth_date = request.form.get("birth_date")
        if birth_date:
            try:
                convict.birth_date = datetime.strptime(birth_date, "%Y-%m-%d").date()
            except ValueError:
                pass

        convict.sex = request.form.get("sex") or None
        convict.status = request.form.get("status") or None
        convict.region = request.form.get("region") or None
        convict.facility = request.form.get("facility") or None
        convict.case_number = request.form.get("case_number") or None
        convict.id_code = request.form.get("id_code") or None
        convict.article_cc = request.form.get("article_cc") or None
        convict.main_punishment = request.form.get("main_punishment") or None
        convict.additional_punishment = request.form.get("additional_punishment") or None

        db.session.commit()
        return redirect(url_for("edit_convict", convict_id=convict.id))

    # ТЕСТЫ ДЛЯ ЭТОГО ЗАКЛЮЧЕННОГО — ВОТ ЭТО ГЛАВНОЕ!
    tests = RiskAssessment.query.filter_by(convict_id=convict.id).all()

    return render_template(
        "convict_edit.html",
        convict=convict,
        tests=tests
    )


@app.route("/convict/<int:convict_id>/assessment", methods=["GET", "POST"])
def convict_assessment(convict_id: int):
    """
    Сторінка оцінки ризику для конкретного засудженого.
    Розділи I–IV з JSON-файлів section1–section4.
    """
    convict = Convict.query.get_or_404(convict_id)

    sections = load_test_sections(max_sections=4)

    # Подтягиваем последнюю оценку, чтобы предзаполнить поля
    last_assessment = (
        RiskAssessment.query
        .filter_by(convict_id=convict.id)
        .order_by(RiskAssessment.assessment_date.desc(), RiskAssessment.id.desc())
        .first()
    )

    prev_answers = {}
    if last_assessment and last_assessment.answers_json:
        try:
            prev_answers = json.loads(last_assessment.answers_json)
        except Exception:
            prev_answers = {}

    if request.method == "POST":
        answers = {}

        for section in sections:
            for q in section.get("questions", []):
                qid = q.get("id")
                if not qid:
                    continue

                qtype = q.get("type")

                if qtype == "checkbox":
                    # несколько чекбоксов с одним name -> список значений
                    vals = [v.strip() for v in request.form.getlist(qid) if v.strip()]
                    if vals:
                        answers[qid] = vals
                else:
                    val = (request.form.get(qid) or "").strip()
                    if val:
                        answers[qid] = val

        assessment = RiskAssessment(
            convict_id=convict.id,
            assessor_name=(request.form.get("assessor_name") or "").strip() or None,
            # пока без автоматического подсчёта баллов
            total_score=None,
            level=None,
            answers_json=json.dumps(answers, ensure_ascii=False),
        )

        db.session.add(assessment)
        db.session.commit()

        # после сохранения возвращаемся на карточку (или можно на эту же страницу)
        return redirect(url_for("view_convict", convict_id=convict.id))

    return render_template(
        "convict_assessment.html",
        convict=convict,
        sections=sections,
        prev_answers=prev_answers,
    )


if __name__ == "__main__":
    # на всякий случай создаём таблицы, если их ещё нет
    with app.app_context():
        db.create_all()
    app.run(debug=True)
