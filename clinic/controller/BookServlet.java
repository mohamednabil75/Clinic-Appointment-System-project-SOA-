package controller;

import java.io.IOException;
import java.net.http.HttpResponse;
import java.util.regex.Pattern;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
@WebServlet("/book")
public class BookServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        request.getRequestDispatcher("/html/book.jsp")
               .forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");
        HttpSession session = request.getSession(false);
        Object patientIdAttribute = session == null
                ? null : session.getAttribute("patient_id");
        int patientId;
        try {
            patientId = Integer.parseInt(
                    patientIdAttribute == null ? "" : patientIdAttribute.toString());
            if (patientId <= 0) {
                throw new NumberFormatException();
            }
        } catch (NumberFormatException e) {
            request.setAttribute("bookingError", "Please log in to book an appointment.");
            renderConfirmation(request, response, HttpServletResponse.SC_UNAUTHORIZED);
            return;
        }

        int doctorId;
        int slotId;
        try {
            doctorId = parsePositiveId(request.getParameter("doctor_id"));
            slotId = parsePositiveId(request.getParameter("slot_id"));
        } catch (NumberFormatException e) {
            request.setAttribute("bookingError", "Choose a valid doctor and time slot.");
            renderConfirmation(request, response, HttpServletResponse.SC_BAD_REQUEST);
            return;
        }

        String reason = request.getParameter("reason");
        reason = reason == null ? "" : reason.trim();
        if (reason.isEmpty()) {
            request.setAttribute("bookingError", "Please enter a reason for your visit.");
            renderConfirmation(request, response, HttpServletResponse.SC_BAD_REQUEST);
            return;
        }

        int rescheduleAppointmentId = 0;
        String rescheduleIdValue = request.getParameter("reschedule_appointment_id");
        if (rescheduleIdValue != null && !rescheduleIdValue.trim().isEmpty()) {
            try {
                rescheduleAppointmentId = parsePositiveId(rescheduleIdValue);
            } catch (NumberFormatException e) {
                request.setAttribute("bookingError", "Choose a valid appointment to reschedule.");
                renderConfirmation(request, response, HttpServletResponse.SC_BAD_REQUEST);
                return;
            }
        }

        ApiHelper api = new ApiHelper();
        if (rescheduleAppointmentId > 0) {
            try {
                HttpResponse<String> original = api.getHttpResponse(
                        "/api/appointments/" + rescheduleAppointmentId,
                        "127.0.0.1",
                        5001
                );
                if (original.statusCode() != HttpServletResponse.SC_OK
                        || !hasJsonNumber(original.body(), "patient_id", patientId)) {
                    request.setAttribute("bookingError", "The appointment to reschedule could not be found.");
                    renderConfirmation(request, response, HttpServletResponse.SC_NOT_FOUND);
                    return;
                }
                if (!hasJsonString(original.body(), "status", "CONFIRMED")) {
                    request.setAttribute("bookingError",
                            "Only confirmed appointments can be rescheduled.");
                    renderConfirmation(request, response, HttpServletResponse.SC_CONFLICT);
                    return;
                }
            } catch (IOException e) {
                request.setAttribute("bookingError",
                        "Appointment service is temporarily unavailable. Please try again.");
                renderConfirmation(request, response,
                        HttpServletResponse.SC_SERVICE_UNAVAILABLE);
                return;
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new ServletException(e);
            }
        }

        String bookingJson = "{\"patient_id\":" + patientId
                + ",\"doctor_id\":" + doctorId
                + ",\"slot_id\":" + slotId
                + ",\"reason\":\"" + escapeJson(reason) + "\"}";

        HttpResponse<String> apiResponse;
        try {
            apiResponse = api.postHttpResponse(
                    "/api/appointments/book",
                    5001,
                    bookingJson
            );
        } catch (IOException e) {
            request.setAttribute("bookingError",
                    "Booking service is temporarily unavailable. Please try again.");
            renderConfirmation(request, response,
                    HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            return;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }

        if (apiResponse.statusCode() == HttpServletResponse.SC_CREATED) {
            if (rescheduleAppointmentId == 0) {
                request.setAttribute("bookingResponse", apiResponse.body());
                renderConfirmation(request, response, apiResponse.statusCode());
                return;
            }

            int replacementAppointmentId = jsonNumberProperty(
                    apiResponse.body(), "appointment_id");
            if (replacementAppointmentId <= 0) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("bookingError",
                        "The replacement was booked, but its appointment ID could not be read. "
                        + "The original appointment was not canceled.");
                request.setAttribute("reschedulePartialFailure", Boolean.TRUE);
                renderConfirmation(request, response,
                        HttpServletResponse.SC_BAD_GATEWAY);
                return;
            }

            HttpResponse<String> cancelOriginal;
            try {
                cancelOriginal = api.putHttpResponse(
                        "/api/appointments/" + rescheduleAppointmentId
                        + "/cancel?notification_type=RESCHEDULED", 5001);
            } catch (IOException e) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("bookingError",
                        "The replacement was booked, but cancellation of the original "
                        + "appointment could not be confirmed. Check your appointments "
                        + "before booking again.");
                request.setAttribute("reschedulePartialFailure", Boolean.TRUE);
                renderConfirmation(request, response,
                        HttpServletResponse.SC_BAD_GATEWAY);
                return;
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new ServletException(e);
            }

            if (cancelOriginal.statusCode() == HttpServletResponse.SC_OK) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("rescheduleCompleted", Boolean.TRUE);
                renderConfirmation(request, response, HttpServletResponse.SC_OK);
                return;
            }

            HttpResponse<String> originalAfterCancel;
            try {
                originalAfterCancel = api.getHttpResponse(
                        "/api/appointments/" + rescheduleAppointmentId,
                        "127.0.0.1",
                        5001
                );
            } catch (IOException e) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("bookingError",
                        "The replacement was booked, but the original appointment's status "
                        + "could not be confirmed. Check your appointments before booking again.");
                request.setAttribute("reschedulePartialFailure", Boolean.TRUE);
                renderConfirmation(request, response,
                        HttpServletResponse.SC_BAD_GATEWAY);
                return;
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new ServletException(e);
            }

            if (originalAfterCancel.statusCode() == HttpServletResponse.SC_OK
                    && hasJsonString(originalAfterCancel.body(), "status", "CANCELLED")) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("rescheduleCompleted", Boolean.TRUE);
                renderConfirmation(request, response, HttpServletResponse.SC_OK);
                return;
            }
            if (originalAfterCancel.statusCode() != HttpServletResponse.SC_OK
                    || !hasJsonString(originalAfterCancel.body(), "status", "CONFIRMED")) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("bookingError",
                        "The replacement was booked, but the original appointment's status "
                        + "changed unexpectedly. Check your appointments to confirm the final status.");
                request.setAttribute("reschedulePartialFailure", Boolean.TRUE);
                renderConfirmation(request, response,
                        HttpServletResponse.SC_BAD_GATEWAY);
                return;
            }

            String cancelFailure = "Could not cancel the original appointment (HTTP "
                    + cancelOriginal.statusCode() + ").";
            try {
                HttpResponse<String> rollback = api.putHttpResponse(
                        "/api/appointments/" + replacementAppointmentId + "/cancel", 5001);
                if (rollback.statusCode() == HttpServletResponse.SC_OK) {
                    request.setAttribute("bookingError",
                            cancelFailure + " The replacement booking was canceled.");
                    renderConfirmation(request, response, cancelOriginal.statusCode());
                } else {
                    request.setAttribute("bookingResponse", apiResponse.body());
                    request.setAttribute("bookingError", cancelFailure
                            + " The replacement could not be canceled (HTTP "
                            + rollback.statusCode() + "); both appointments may remain active.");
                    request.setAttribute("reschedulePartialFailure", Boolean.TRUE);
                    renderConfirmation(request, response,
                            HttpServletResponse.SC_BAD_GATEWAY);
                }
            } catch (IOException e) {
                request.setAttribute("bookingResponse", apiResponse.body());
                request.setAttribute("bookingError", cancelFailure
                        + " The replacement cancellation could not be confirmed; "
                        + "both appointments may remain active.");
                request.setAttribute("reschedulePartialFailure", Boolean.TRUE);
                renderConfirmation(request, response,
                        HttpServletResponse.SC_BAD_GATEWAY);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new ServletException(e);
            }
        } else {
            request.setAttribute("bookingError", apiResponse.body());
            renderConfirmation(request, response, apiResponse.statusCode());
        }
    }

    private void renderConfirmation(HttpServletRequest request,
                                    HttpServletResponse response,
                                    int status)
            throws ServletException, IOException {
        response.setStatus(status);
        request.getRequestDispatcher("/html/confirmation.jsp").forward(request, response);
    }

    private int parsePositiveId(String value) {
        int id = Integer.parseInt(value == null ? "" : value.trim());
        if (id <= 0) {
            throw new NumberFormatException();
        }
        return id;
    }

    private boolean hasJsonNumber(String json, String key, int value) {
        return Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*"
                + value + "(?:\\s*[,}])").matcher(json).find();
    }

    private boolean hasJsonString(String json, String key, String value) {
        return Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\""
                + Pattern.quote(value) + "\"").matcher(json).find();
    }

    private int jsonNumberProperty(String json, String key) {
        java.util.regex.Matcher matcher = Pattern.compile(
                "\"" + Pattern.quote(key) + "\"\\s*:\\s*(\\d+)")
                .matcher(json);
        if (!matcher.find()) {
            return 0;
        }
        try {
            return Integer.parseInt(matcher.group(1));
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    private String escapeJson(String value) {
        StringBuilder escaped = new StringBuilder(value.length());
        for (int i = 0; i < value.length(); i++) {
            char character = value.charAt(i);
            switch (character) {
                case '"':
                    escaped.append("\\\"");
                    break;
                case '\\':
                    escaped.append("\\\\");
                    break;
                case '\b':
                    escaped.append("\\b");
                    break;
                case '\f':
                    escaped.append("\\f");
                    break;
                case '\n':
                    escaped.append("\\n");
                    break;
                case '\r':
                    escaped.append("\\r");
                    break;
                case '\t':
                    escaped.append("\\t");
                    break;
                default:
                    if (character < 0x20) {
                        escaped.append(String.format("\\u%04x", (int) character));
                    } else {
                        escaped.append(character);
                    }
            }
        }
        return escaped.toString();
    }
}