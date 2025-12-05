from flask_sqlalchemy import SQLAlchemy
from flask import Flask
from datetime import date, datetime

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)

    # SQLite – лежит в корне проекта рядом с app.py
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///kasandra.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    # === МОДЕЛИ ===

    class Convict(db.Model):
        __tablename__ = "convicts"

        id = db.Column(db.Integer, primary_key=True)

        last_name = db.Column(db.String(100), nullable=False)
        first_name = db.Column(db.String(100), nullable=False)
        patronymic = db.Column(db.String(100))

        birth_date = db.Column(db.Date)
        sex = db.Column(db.String(1))

        region = db.Column(db.String(100))
        facility = db.Column(db.String(100))
        case_number = db.Column(db.String(50))
        id_code = db.Column(db.String(20))

        status = db.Column(db.String(20), default="Активні")

        article_cc = db.Column(db.String(50))
        main_punishment = db.Column(db.String(100))
        additional_punishment = db.Column(db.String(100))

        def full_name(self):
            return f"{self.last_name} {self.first_name} {self.patronymic or ''}".strip()

    class RiskAssessment(db.Model):
        __tablename__ = "risk_assessments"

        id = db.Column(db.Integer, primary_key=True)

        convict_id = db.Column(
            db.Integer,
            db.ForeignKey("convicts.id"),
            nullable=False,
            index=True,
        )

        assessment_date = db.Column(db.Date, nullable=False, default=date.today)
        assessor_name = db.Column(db.String(150))

        total_score = db.Column(db.Integer)
        level = db.Column(db.String(20))

        answers_json = db.Column(db.Text)

        convict = db.relationship(
            "Convict",
            backref=db.backref("assessments", lazy="dynamic")
        )

    class Movement(db.Model):
        """
        Перемещения засудженого між установами
        """
        __tablename__ = "movements"

        id = db.Column(db.Integer, primary_key=True)

        convict_id = db.Column(
            db.Integer,
            db.ForeignKey("convicts.id"),
            nullable=False,
            index=True,
        )

        from_facility = db.Column(db.String(100))   # Звідки
        to_facility = db.Column(db.String(100))     # Куди
        start_date = db.Column(db.Date)             # Прибуття / початок
        end_date = db.Column(db.Date)               # Вибуття
        comment = db.Column(db.String(255))         # Примітка

        convict = db.relationship(
            "Convict",
            backref=db.backref("movements", lazy="dynamic")
        )

    class MovementDocument(db.Model):
        """
        Документы, прикрепленные к перемещению
        """
        __tablename__ = "movement_documents"

        id = db.Column(db.Integer, primary_key=True)

        movement_id = db.Column(
            db.Integer,
            db.ForeignKey("movements.id"),
            nullable=False
        )

        filename = db.Column(db.String(255), nullable=False)    # имя для пользователя
        stored_name = db.Column(db.String(255), nullable=False) # имя на диске
        uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
        note = db.Column(db.String(255))

        movement = db.relationship(
            "Movement",
            backref=db.backref("documents", lazy="dynamic")
        )

    return app, Convict, RiskAssessment, Movement, MovementDocument
