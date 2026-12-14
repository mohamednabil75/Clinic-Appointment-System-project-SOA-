package controller;

import java.io.IOException;
import java.net.http.HttpResponse;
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

        String bookingJson = "{\"patient_id\":" + patientId
                + ",\"doctor_id\":" + doctorId
                + ",\"slot_id\":" + slotId
                + ",\"reason\":\"" + escapeJson(reason) + "\"}";

        HttpResponse<String> apiResponse;
        try {
            apiResponse = new ApiHelper().postHttpResponse(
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
            request.setAttribute("bookingResponse", apiResponse.body());
        } else {
            request.setAttribute("bookingError", apiResponse.body());
        }
        renderConfirmation(request, response, apiResponse.statusCode());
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