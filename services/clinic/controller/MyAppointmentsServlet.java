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

@WebServlet("/myappointments")
public class MyAppointmentsServlet extends HttpServlet {

    private static final String VIEW = "/html/myappointments.jsp";

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {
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
            response.sendRedirect(request.getContextPath() + "/Login");
            return;
        }

        request.setAttribute("patientId", patientId);
        try {
            HttpResponse<String> apiResponse = new ApiHelper().getHttpResponse(
                    "/api/appointments?patient_id=" + patientId,
                    "127.0.0.1",
                    5001
            );
            if (apiResponse.statusCode() != HttpServletResponse.SC_OK) {
                response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
                request.setAttribute(
                        "appointmentsError",
                        "Appointment service returned HTTP " + apiResponse.statusCode() + "."
                );
            } else {
                request.setAttribute("appointmentsJson", apiResponse.body());
            }
        } catch (IOException e) {
            response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            request.setAttribute(
                    "appointmentsError",
                    "Appointment service is temporarily unavailable. Please try again."
            );
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }

        request.getRequestDispatcher(VIEW).forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {
        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");

        HttpSession session = request.getSession(false);
        Object patientIdAttribute = session == null
                ? null : session.getAttribute("patient_id");
        int patientId;
        int appointmentId;
        try {
            patientId = Integer.parseInt(
                    patientIdAttribute == null ? "" : patientIdAttribute.toString());
            appointmentId = Integer.parseInt(
                    request.getParameter("appointment_id") == null
                            ? "" : request.getParameter("appointment_id").trim());
            if (patientId <= 0 || appointmentId <= 0) {
                throw new NumberFormatException();
            }
        } catch (NumberFormatException e) {
            response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
            response.getWriter().write("{\"error\":{\"message\":\"Please log in and choose a valid appointment.\"}}");
            return;
        }

        try {
            ApiHelper api = new ApiHelper();
            HttpResponse<String> appointment = api.getHttpResponse(
                    "/api/appointments/" + appointmentId, "127.0.0.1", 5001);
            if (appointment.statusCode() != HttpServletResponse.SC_OK
                    || !hasJsonNumber(appointment.body(), "patient_id", patientId)) {
                response.setStatus(HttpServletResponse.SC_NOT_FOUND);
                response.getWriter().write("{\"error\":{\"message\":\"Appointment not found.\"}}");
                return;
            }

            HttpResponse<String> cancel = api.putHttpResponse(
                    "/api/appointments/" + appointmentId + "/cancel", 5001);
            response.setStatus(cancel.statusCode());
            response.getWriter().write(cancel.body());
        } catch (IOException e) {
            response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            response.getWriter().write("{\"error\":{\"message\":\"Appointment service is temporarily unavailable. Please try again.\"}}");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }
    }

    private boolean hasJsonNumber(String json, String key, int value) {
        return Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*"
                + value + "(?:\\s*[,}])").matcher(json).find();
    }
}
