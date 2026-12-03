from flask import Flask
from flask_cors import CORS
from flask_restful import Api, Resource

from config import Config
from extensions import db, migrate
from resources import (
    Health,
    IncrementCompletedVisits,
    PatientAppointments,
    PatientLogin,
    PatientProfile,
    RegisterPatient,
)

def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    CORS(app)
    db.init_app(app)
    # migrate.init_app(app, db)

    api = Api(app)
    api.add_resource(RegisterPatient, "/api/patients/register")
    api.add_resource(PatientLogin, "/api/patients/login")
    api.add_resource(PatientProfile, "/api/patients/<int:patient_id>")
    api.add_resource(PatientAppointments, "/api/patients/<int:patient_id>/appointments")
    api.add_resource(IncrementCompletedVisits, "/api/patients/<int:patient_id>/visits")
    api.add_resource(Health, "/health")
    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=app.config["PORT"])