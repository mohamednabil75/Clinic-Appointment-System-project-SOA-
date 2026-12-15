"""Unit tests for the Appointment Service (Phase 1 & Phase 2)."""

from datetime import datetime
from typing import Any
import unittest
from unittest.mock import MagicMock, patch

import mysql.connector
import requests

import app as appointment_app


def make_response(status_code, payload=None):
    resp = MagicMock()
    resp.status_code = status_code
    if payload is not None:
        resp.json.return_value = payload
    else:
        resp.json.side_effect = ValueError("No JSON")
    return resp


class FakeCursor:
    def __init__(self, db_state):
        self.db_state = db_state
        self.lastrowid = None
        self.rowcount = 0
        self._results = []

    def execute(self, sql: str, params: tuple[Any, ...] = ()):
        normalized = " ".join(sql.split())
        self.db_state["queries"].append((normalized, params))

        if normalized.startswith("INSERT INTO appointments"):
            patient_id, doctor_id, slot_id, reason = params
            new_id = self.db_state["next_id"]
            self.db_state["next_id"] += 1
            now = datetime(2026, 12, 13, 12, 0, new_id)
            row = {
                "appointment_id": new_id,
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "slot_id": slot_id,
                "reason": reason,
                "status": "CONFIRMED",
                "created_at": now,
                "updated_at": now,
            }
            self.db_state["rows"][new_id] = row
            self.lastrowid = new_id
            self.rowcount = 1
        elif normalized.startswith("UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s"):
            status, appt_id, expected_status = params
            row = self.db_state["rows"].get(appt_id)
            if row and row["status"] == expected_status:
                row["status"] = status
                self.rowcount = 1
            else:
                self.rowcount = 0
        elif normalized.startswith("UPDATE appointments SET status = %s WHERE appointment_id = %s"):
            status, appt_id = params
            if appt_id in self.db_state["rows"]:
                self.db_state["rows"][appt_id]["status"] = status
                self.rowcount = 1
            else:
                self.rowcount = 0
        elif "FROM appointments WHERE appointment_id = %s" in normalized:
            appt_id = params[0]
            row = self.db_state["rows"].get(appt_id)
            self._results = [dict(row)] if row else []
        elif "FROM appointments WHERE doctor_id = %s AND patient_id = %s" in normalized:
            doctor_id, patient_id = params
            matching = [
                dict(r) for r in self.db_state["rows"].values()
                if r["doctor_id"] == doctor_id and r["patient_id"] == patient_id
            ]
            matching.sort(key=lambda r: r["appointment_id"])
            self._results = matching
        elif "FROM appointments WHERE doctor_id = %s" in normalized:
            doctor_id = params[0]
            matching = [
                dict(r) for r in self.db_state["rows"].values() if r["doctor_id"] == doctor_id
            ]
            matching.sort(key=lambda r: r["appointment_id"])
            self._results = matching
        elif "FROM appointments WHERE patient_id = %s" in normalized:
            patient_id = params[0]
            matching = [
                dict(r) for r in self.db_state["rows"].values() if r["patient_id"] == patient_id
            ]
            matching.sort(key=lambda r: (r["created_at"], r["appointment_id"]), reverse=True)
            self._results = matching

    def fetchone(self):
        return self._results[0] if self._results else None

    def fetchall(self):
        return list(self._results)

    def close(self):
        pass


class FakeConnection:
    def __init__(self, db_state):
        self.db_state = db_state

    def cursor(self, dictionary=False):
        return FakeCursor(self.db_state)

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


class AppointmentServiceTests(unittest.TestCase):
    def setUp(self):
        appointment_app.app.config["TESTING"] = True
        self.client = appointment_app.app.test_client()
        self.db_state = {"next_id": 15, "rows": {}, "queries": []}

    def _fake_conn(self):
        return FakeConnection(self.db_state)

    # ------------------------------------------------------------------
    # Phase 1: Health
    # ------------------------------------------------------------------
    def test_health(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"service": "appointment", "status": "UP"})

    # ------------------------------------------------------------------
    # Booking Success
    # ------------------------------------------------------------------
    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.requests.request")
    @patch("app.get_connection")
    def test_book_appointment_success(self, mock_conn, mock_request, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn

        def request_side_effect(method, url, json=None, timeout=None):
            if method == "GET" and url.endswith("/api/patients/3"):
                return make_response(200, {"patient_id": 3, "name": "Sara"})
            if method == "GET" and url.endswith("/api/slots/2"):
                return make_response(200, {
                    "slot_id": 2,
                    "doctor_id": 1,
                    "slot_date": "2026-12-27",
                    "start_time": "10:30",
                    "status": "AVAILABLE",
                })
            if method == "GET" and url.endswith("/api/doctors/1"):
                return make_response(200, {
                    "doctor_id": 1,
                    "name": "Dr. Mona Khaled",
                    "room": "A-101",
                })
            if method == "PUT" and url.endswith("/api/slots/2/reserve"):
                return make_response(200, {
                    "slot_id": 2,
                    "doctor_id": 1,
                    "slot_date": "2026-12-27",
                    "start_time": "10:30",
                    "status": "BOOKED",
                })
            if method == "POST" and url.endswith("/api/billing/invoices"):
                self.assertEqual(json, {"appointment_id": 15, "patient_id": 3, "doctor_id": 1})
                return make_response(201, {
                    "invoice_id": 9,
                    "appointment_id": 15,
                    "status": "ISSUED",
                    "total": 135.0,
                    "insurance_covered": 432.0,
                    "booking_fee": 32.0,
                })
            raise AssertionError(f"Unexpected call: {method} {url}")

        mock_request.side_effect = request_side_effect
        mock_post.return_value = make_response(201, {"logged": 2})

        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3,
            "doctor_id": 1,
            "slot_id": 2,
            "reason": "Regular checkup",
        })

        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.get_json(), {
            "appointment_id": 15,
            "status": "CONFIRMED",
            "doctor": {"doctor_id": 1, "name": "Dr. Mona Khaled", "room": "A-101"},
            "slot": {"slot_id": 2, "slot_date": "2026-12-27", "start_time": "10:30"},
            "invoice": {"total": 135.0, "insurance_covered": 432.0, "booking_fee": 32.0},
            "notification": "SENT",
        })
        self.assertEqual(self.db_state["rows"][15]["status"], "CONFIRMED")
        mock_put.assert_not_called()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def test_book_validation_errors(self):
        invalid_payloads = [
            None,
            [],
            {},
            {"patient_id": 3, "doctor_id": 1, "slot_id": 2},
            {"patient_id": 0, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"},
            {"patient_id": -1, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"},
            {"patient_id": "3", "doctor_id": 1, "slot_id": 2, "reason": "Checkup"},
            {"patient_id": True, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"},
            {"patient_id": 3, "doctor_id": 0, "slot_id": 2, "reason": "Checkup"},
            {"patient_id": 3, "doctor_id": 1, "slot_id": -5, "reason": "Checkup"},
            {"patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "   "},
            {"patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "x" * 256},
        ]
        for payload in invalid_payloads:
            if payload is None:
                resp = self.client.post(
                    "/api/appointments/book", data="not json", content_type="application/json"
                )
            else:
                resp = self.client.post("/api/appointments/book", json=payload)
            self.assertEqual(resp.status_code, 400, f"Failed for payload={payload}")
            self.assertEqual(resp.get_json()["error"]["code"], "VALIDATION_ERROR")

    # ------------------------------------------------------------------
    # External Service Errors
    # ------------------------------------------------------------------
    @patch("app.requests.request")
    def test_patient_not_found(self, mock_request):
        mock_request.return_value = make_response(404, {"error": {"code": "PATIENT_NOT_FOUND"}})
        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 999, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.get_json()["error"]["code"], "NOT_FOUND")

    @patch("app.requests.request")
    def test_patient_service_unavailable(self, mock_request):
        mock_request.side_effect = requests.ConnectionError("connection refused")
        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.get_json()["error"]["code"], "SERVICE_UNAVAILABLE")

    @patch("app.requests.request")
    def test_slot_not_found(self, mock_request):
        mock_request.side_effect = [
            make_response(200, {"patient_id": 3}),
            make_response(404, {"error": {"code": "NOT_FOUND"}}),
        ]
        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 999, "reason": "Checkup"
        })
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.get_json()["error"]["code"], "NOT_FOUND")

    @patch("app.requests.request")
    def test_doctor_service_unavailable(self, mock_request):
        mock_request.side_effect = [
            make_response(200, {"patient_id": 3}),
            requests.Timeout("timed out"),
        ]
        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.get_json()["error"]["code"], "SERVICE_UNAVAILABLE")

    @patch("app.requests.request")
    def test_doctor_slot_mismatch(self, mock_request):
        mock_request.side_effect = [
            make_response(200, {"patient_id": 3}),
            make_response(200, {"slot_id": 2, "doctor_id": 2, "status": "AVAILABLE"}),
        ]
        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json()["error"]["code"], "VALIDATION_ERROR")

    @patch("app.requests.request")
    def test_slot_already_booked(self, mock_request):
        mock_request.side_effect = [
            make_response(200, {"patient_id": 3}),
            make_response(200, {"slot_id": 2, "doctor_id": 1, "status": "AVAILABLE"}),
            make_response(200, {"doctor_id": 1, "name": "Dr. Mona", "room": "A-101"}),
            make_response(409, {"error": {"code": "SLOT_NOT_AVAILABLE"}}),
        ]
        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.get_json()["error"]["code"], "SLOT_NOT_AVAILABLE")

    # ------------------------------------------------------------------
    # Compensation when Billing fails
    # ------------------------------------------------------------------
    @patch("app.requests.put")
    @patch("app.requests.request")
    @patch("app.get_connection")
    def test_billing_failure_triggers_compensation(self, mock_conn, mock_request, mock_put):
        mock_conn.side_effect = self._fake_conn
        mock_request.side_effect = [
            make_response(200, {"patient_id": 3}),
            make_response(200, {
                "slot_id": 2, "doctor_id": 1, "slot_date": "2026-12-27", "start_time": "10:30"
            }),
            make_response(200, {"doctor_id": 1, "name": "Dr. Mona", "room": "A-101"}),
            make_response(200, {
                "slot_id": 2, "doctor_id": 1, "slot_date": "2026-12-27", "start_time": "10:30",
                "status": "BOOKED",
            }),
            make_response(503, {"error": {"code": "SERVICE_UNAVAILABLE", "message": "Billing down"}}),
        ]
        mock_put.return_value = make_response(200, {"slot_id": 2, "status": "AVAILABLE"})

        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })

        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.get_json()["error"]["code"], "SERVICE_UNAVAILABLE")
        called_urls = [c[0][0] for c in mock_put.call_args_list]
        self.assertTrue(any(u.endswith("/api/slots/2/release") for u in called_urls))
        self.assertTrue(any(u.endswith("/api/billing/invoices/15/cancel") for u in called_urls))
        self.assertEqual(self.db_state["rows"][15]["status"], "CANCELLED")

    # ------------------------------------------------------------------
    # Notification Failure does NOT cancel booking
    # ------------------------------------------------------------------
    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.requests.request")
    @patch("app.get_connection")
    def test_notification_failure_still_returns_201(self, mock_conn, mock_request, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn
        mock_request.side_effect = [
            make_response(200, {"patient_id": 3}),
            make_response(200, {
                "slot_id": 2, "doctor_id": 1, "slot_date": "2026-12-27", "start_time": "10:30"
            }),
            make_response(200, {"doctor_id": 1, "name": "Dr. Mona", "room": "A-101"}),
            make_response(200, {
                "slot_id": 2, "doctor_id": 1, "slot_date": "2026-12-27", "start_time": "10:30",
                "status": "BOOKED",
            }),
            make_response(201, {
                "invoice_id": 9, "total": 135.0, "insurance_covered": 432.0, "booking_fee": 32.0
            }),
        ]
        mock_post.side_effect = requests.ConnectionError("notification service down")

        resp = self.client.post("/api/appointments/book", json={
            "patient_id": 3, "doctor_id": 1, "slot_id": 2, "reason": "Checkup"
        })

        self.assertEqual(resp.status_code, 201)
        body = resp.get_json()
        self.assertEqual(body["status"], "CONFIRMED")
        self.assertEqual(body["notification"], "FAILED")
        self.assertEqual(self.db_state["rows"][15]["status"], "CONFIRMED")
        mock_put.assert_not_called()

    # ------------------------------------------------------------------
    # GET Endpoints
    # ------------------------------------------------------------------
    @patch("app.get_connection")
    def test_get_appointment_by_id_found(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        self.db_state["rows"][15] = {
            "appointment_id": 15,
            "patient_id": 3,
            "doctor_id": 1,
            "slot_id": 2,
            "reason": "Regular checkup",
            "status": "CONFIRMED",
            "created_at": datetime(2026, 12, 13, 10, 0, 0),
            "updated_at": datetime(2026, 12, 13, 10, 0, 0),
        }

        resp = self.client.get("/api/appointments/15")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["appointment_id"], 15)
        self.assertEqual(body["status"], "CONFIRMED")

    @patch("app.get_connection")
    def test_get_appointment_by_id_not_found(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        resp = self.client.get("/api/appointments/999")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.get_json()["error"]["code"], "NOT_FOUND")

    @patch("app.get_connection")
    def test_list_patient_appointments_newest_first(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        self.db_state["rows"][10] = {
            "appointment_id": 10,
            "patient_id": 3,
            "doctor_id": 1,
            "slot_id": 1,
            "reason": "Older visit",
            "status": "CONFIRMED",
            "created_at": datetime(2026, 12, 10, 9, 0, 0),
            "updated_at": datetime(2026, 12, 10, 9, 0, 0),
        }
        self.db_state["rows"][15] = {
            "appointment_id": 15,
            "patient_id": 3,
            "doctor_id": 2,
            "slot_id": 5,
            "reason": "Newer visit",
            "status": "CONFIRMED",
            "created_at": datetime(2026, 12, 13, 10, 0, 0),
            "updated_at": datetime(2026, 12, 13, 10, 0, 0),
        }
        self.db_state["rows"][16] = {
            "appointment_id": 16,
            "patient_id": 4,
            "doctor_id": 1,
            "slot_id": 3,
            "reason": "Other patient",
            "status": "CONFIRMED",
            "created_at": datetime(2026, 12, 13, 11, 0, 0),
            "updated_at": datetime(2026, 12, 13, 11, 0, 0),
        }

        resp = self.client.get("/api/appointments?patient_id=3")
        self.assertEqual(resp.status_code, 200)
        items = resp.get_json()
        self.assertEqual([item["appointment_id"] for item in items], [15, 10])
        self.assertIn("ORDER BY created_at DESC, appointment_id DESC", self.db_state["queries"][-1][0])

    def test_list_patient_appointments_invalid_patient_id(self):
        for query in ("", "?patient_id=0", "?patient_id=-2", "?patient_id=abc"):
            resp = self.client.get(f"/api/appointments{query}")
            self.assertEqual(resp.status_code, 400, f"Failed for query={query}")
            self.assertEqual(resp.get_json()["error"]["code"], "VALIDATION_ERROR")

    @patch("app.get_connection")
    def test_database_error_returns_503_without_stacktrace(self, mock_conn):
        mock_conn.side_effect = mysql.connector.Error("Connection refused")
        resp = self.client.get("/api/appointments/15")
        self.assertEqual(resp.status_code, 503)
        body = resp.get_json()
        self.assertEqual(body["error"]["code"], "SERVICE_UNAVAILABLE")
        self.assertNotIn("Traceback", resp.get_data(as_text=True))

    # ------------------------------------------------------------------
    # Phase 3: Cancellation
    # ------------------------------------------------------------------
    def _seed_row(self, appt_id=15, patient_id=3, doctor_id=1, slot_id=2, status="CONFIRMED"):
        self.db_state["rows"][appt_id] = {
            "appointment_id": appt_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            "slot_id": slot_id,
            "reason": "Checkup",
            "status": status,
            "created_at": datetime(2026, 12, 13, 10, 0, 0),
            "updated_at": datetime(2026, 12, 13, 10, 0, 0),
        }

    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_cancel_appointment_success_and_repeat_conflict(self, mock_conn, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.side_effect = [
            make_response(200, {"slot_id": 2, "status": "AVAILABLE"}),
            make_response(200, {"appointment_id": 15, "status": "CANCELLED"}),
        ]
        mock_post.return_value = make_response(201, {"logged": 2})

        resp = self.client.put("/api/appointments/15/cancel")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["status"], "CANCELLED")
        self.assertEqual(body["notification"], "SENT")
        self.assertEqual(mock_put.call_count, 2)

        # Repeated cancellation must return 409 without repeating side effects
        resp2 = self.client.put("/api/appointments/15/cancel")
        self.assertEqual(resp2.status_code, 409)
        self.assertEqual(resp2.get_json()["error"]["code"], "INVALID_STATUS")
        self.assertEqual(mock_put.call_count, 2)
        self.assertEqual(mock_post.call_count, 1)

    @patch("app.get_connection")
    def test_cancel_appointment_not_found(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        resp = self.client.put("/api/appointments/999/cancel")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.get_json()["error"]["code"], "NOT_FOUND")

    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_cancel_completed_appointment_returns_409(self, mock_conn, mock_put):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="COMPLETED")
        resp = self.client.put("/api/appointments/15/cancel")
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.get_json()["error"]["code"], "INVALID_STATUS")
        mock_put.assert_not_called()

    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_cancel_slot_release_failure_returns_503(self, mock_conn, mock_put):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.side_effect = requests.ConnectionError("doctor down")
        resp = self.client.put("/api/appointments/15/cancel")
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(self.db_state["rows"][15]["status"], "CONFIRMED")

    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_cancel_billing_failure_re_reserves_slot_and_returns_503(self, mock_conn, mock_put):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.side_effect = [
            make_response(200, {"slot_id": 2, "status": "AVAILABLE"}),
            make_response(503, {"error": {"code": "SERVICE_UNAVAILABLE"}}),
            make_response(200, {"slot_id": 2, "status": "BOOKED"}),
        ]
        resp = self.client.put("/api/appointments/15/cancel")
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(self.db_state["rows"][15]["status"], "CONFIRMED")
        self.assertTrue(mock_put.call_args_list[2][0][0].endswith("/api/slots/2/reserve"))

    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_cancel_notification_failure_still_returns_200(self, mock_conn, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.side_effect = [
            make_response(200, {"slot_id": 2, "status": "AVAILABLE"}),
            make_response(200, {"appointment_id": 15, "status": "CANCELLED"}),
        ]
        mock_post.side_effect = requests.Timeout("notif down")
        resp = self.client.put("/api/appointments/15/cancel")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "CANCELLED")
        self.assertEqual(resp.get_json()["notification"], "FAILED")

    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_reschedule_sends_rescheduled_notification(self, mock_conn, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(34, status="CONFIRMED")
        mock_put.side_effect = [
            make_response(200, {"slot_id": 2, "status": "AVAILABLE"}),
            make_response(200, {"appointment_id": 34, "status": "CANCELLED"}),
        ]
        mock_post.return_value = make_response(201, {"logged": 2})

        resp = self.client.put(
            "/api/appointments/34/cancel?notification_type=RESCHEDULED")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "CANCELLED")
        self.assertEqual(resp.get_json()["notification"], "SENT")
        self.assertEqual(
            mock_post.call_args.kwargs["json"],
            {"appointment_id": 34, "type": "RESCHEDULED"},
        )

    @patch("app.get_connection")
    def test_cancel_rejects_unknown_notification_type_before_side_effects(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(34, status="CONFIRMED")

        resp = self.client.put(
            "/api/appointments/34/cancel?notification_type=UNKNOWN")

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json()["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(self.db_state["rows"][34]["status"], "CONFIRMED")

    # ------------------------------------------------------------------
    # Phase 3: Completion
    # ------------------------------------------------------------------
    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_complete_appointment_success_and_repeat_conflict(self, mock_conn, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.return_value = make_response(200, {"patient_id": 3, "completed_visits": 1})
        mock_post.return_value = make_response(201, {"logged": 2})

        resp = self.client.put("/api/appointments/15/complete")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["status"], "COMPLETED")
        self.assertEqual(body["completed_visits"], 1)
        self.assertEqual(body["notification"], "SENT")
        mock_put.assert_called_once()

        # Repeated completion must return 409 and never increment visits again
        resp2 = self.client.put("/api/appointments/15/complete")
        self.assertEqual(resp2.status_code, 409)
        self.assertEqual(resp2.get_json()["error"]["code"], "INVALID_STATUS")
        mock_put.assert_called_once()

    @patch("app.get_connection")
    def test_complete_appointment_not_found(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        resp = self.client.put("/api/appointments/999/complete")
        self.assertEqual(resp.status_code, 404)

    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_complete_cancelled_appointment_returns_409(self, mock_conn, mock_put):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CANCELLED")
        resp = self.client.put("/api/appointments/15/complete")
        self.assertEqual(resp.status_code, 409)
        mock_put.assert_not_called()

    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_complete_patient_service_failure_reverts_status_and_returns_503(self, mock_conn, mock_put):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.side_effect = requests.ConnectionError("patient down")
        resp = self.client.put("/api/appointments/15/complete")
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(self.db_state["rows"][15]["status"], "CONFIRMED")

    @patch("app.requests.post")
    @patch("app.requests.put")
    @patch("app.get_connection")
    def test_complete_notification_failure_still_returns_200(self, mock_conn, mock_put, mock_post):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, status="CONFIRMED")
        mock_put.return_value = make_response(200, {"patient_id": 3, "completed_visits": 2})
        mock_post.side_effect = requests.ConnectionError("notif down")
        resp = self.client.put("/api/appointments/15/complete")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "COMPLETED")
        self.assertEqual(resp.get_json()["notification"], "FAILED")

    # ------------------------------------------------------------------
    # Phase 3: Doctor + Date Retrieval (F1)
    # ------------------------------------------------------------------
    @patch("app.requests.request")
    @patch("app.get_connection")
    def test_list_appointments_by_doctor_and_date(self, mock_conn, mock_request):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, patient_id=3, doctor_id=1, slot_id=2, status="CONFIRMED")
        self._seed_row(16, patient_id=4, doctor_id=1, slot_id=3, status="COMPLETED")
        self._seed_row(17, patient_id=3, doctor_id=1, slot_id=4, status="CONFIRMED")

        def req_side_effect(method, url, json=None, timeout=None):
            if url.endswith("/api/slots/2"):
                return make_response(200, {"slot_id": 2, "slot_date": "2026-12-27", "start_time": "10:30"})
            if url.endswith("/api/slots/3"):
                return make_response(200, {"slot_id": 3, "slot_date": "2026-12-27", "start_time": "10:00"})
            if url.endswith("/api/slots/4"):
                return make_response(200, {"slot_id": 4, "slot_date": "2026-12-28", "start_time": "11:00"})
            if url.endswith("/api/patients/3"):
                return make_response(200, {"patient_id": 3, "name": "Sara Ali"})
            if url.endswith("/api/patients/4"):
                return make_response(200, {"patient_id": 4, "name": "Omar Hassan"})
            raise AssertionError(f"Unexpected call {url}")

        mock_request.side_effect = req_side_effect

        resp = self.client.get("/api/appointments?doctor_id=1&date=2026-12-27")
        self.assertEqual(resp.status_code, 200)
        items = resp.get_json()
        self.assertEqual([i["appointment_id"] for i in items], [16, 15])
        self.assertEqual(items[0]["patient_name"], "Omar Hassan")
        self.assertEqual(items[0]["start_time"], "10:00")
        self.assertEqual(items[1]["patient_name"], "Sara Ali")
        self.assertEqual(items[1]["start_time"], "10:30")

    @patch("app.get_connection")
    def test_list_appointments_by_doctor_and_date_empty(self, mock_conn):
        mock_conn.side_effect = self._fake_conn
        resp = self.client.get("/api/appointments?doctor_id=1&date=2026-12-27")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), [])

    def test_list_appointments_doctor_date_validation_errors(self):
        for query in (
            "?doctor_id=1",
            "?date=2026-12-27",
            "?doctor_id=0&date=2026-12-27",
            "?doctor_id=abc&date=2026-12-27",
            "?doctor_id=1&date=27-12-2026",
            "?doctor_id=1&date=2026-12-27&patient_id=0",
        ):
            resp = self.client.get(f"/api/appointments{query}")
            self.assertEqual(resp.status_code, 400, f"Failed for {query}")
            self.assertEqual(resp.get_json()["error"]["code"], "VALIDATION_ERROR")

    @patch("app.requests.request")
    @patch("app.get_connection")
    def test_list_appointments_doctor_service_unavailable(self, mock_conn, mock_request):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, patient_id=3, doctor_id=1, slot_id=2)
        mock_request.side_effect = requests.ConnectionError("doctor down")
        resp = self.client.get("/api/appointments?doctor_id=1&date=2026-12-27")
        self.assertEqual(resp.status_code, 503)

    @patch("app.requests.request")
    @patch("app.get_connection")
    def test_list_appointments_patient_service_unavailable(self, mock_conn, mock_request):
        mock_conn.side_effect = self._fake_conn
        self._seed_row(15, patient_id=3, doctor_id=1, slot_id=2)
        mock_request.side_effect = [
            make_response(200, {"slot_id": 2, "slot_date": "2026-12-27", "start_time": "10:30"}),
            requests.Timeout("patient down"),
        ]
        resp = self.client.get("/api/appointments?doctor_id=1&date=2026-12-27")
        self.assertEqual(resp.status_code, 503)


if __name__ == "__main__":
    unittest.main()
