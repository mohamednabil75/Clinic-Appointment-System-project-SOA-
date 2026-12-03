"""
MediBook - Appointment Service (port 5001)

Owns the table: appointments.
Orchestrates the other services (book, cancel, complete) - added in Phases 2 and 3.

Phase 1 endpoints
    GET /health
"""

import mysql.connector
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import config

app = Flask(__name__)
app.json.sort_keys = False          # keep the JSON keys in the order we write them


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

def get_connection():
    """Open a new MySQL connection using the settings in config.py."""
    return mysql.connector.connect(**config.DB_CONFIG)


def error_response(status, code, message):
    """Ground rule 3: one error format for every error."""
    return jsonify({"error": {"code": code, "message": message}}), status


# ----------------------------------------------------------------------
# Error handlers: always JSON, never an HTML error page
# ----------------------------------------------------------------------

@app.errorhandler(HTTPException)
def handle_http_error(e):
    codes = {400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error_response(e.code, codes.get(e.code, "ERROR"), e.description)


@app.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    app.logger.error("Database error: %s", e)
    return error_response(503, "SERVICE_UNAVAILABLE", "Database is not available")


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response(500, "INTERNAL_ERROR", "Unexpected server error")


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}), 200


if __name__ == "__main__":
    print(f"{config.CLINIC_NAME} - Appointment Service on port {config.PORT}")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
