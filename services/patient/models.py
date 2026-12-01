from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


class Patient(db.Model):
    __tablename__ = "patients"

    patient_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False, unique=True)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    insurance_plan_code = db.Column(db.String(20), nullable=True)
    completed_visits = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_patient_data(self):
        return {
            "patient_id": self.patient_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "insurance_plan_code": self.insurance_plan_code,
            "completed_visits": self.completed_visits,
        }