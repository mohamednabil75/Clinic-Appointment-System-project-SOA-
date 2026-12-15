package controller;

import java.io.IOException;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/slots")
public class SlotsServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        String doctorId = request.getParameter("doctor_id");
        doctorId = doctorId == null ? "" : doctorId.trim();
        String date = request.getParameter("date");
        date = date == null || date.trim().isEmpty() ? "2026-12-27" : date.trim();

        String selectionError = null;
        try {
            date = LocalDate.parse(date).toString();
        } catch (DateTimeParseException e) {
            date = "";
            selectionError = "Please choose a valid date.";
        }

        if (!doctorId.isEmpty()) {
            try {
                int parsedDoctorId = Integer.parseInt(doctorId);
                if (parsedDoctorId <= 0) {
                    throw new NumberFormatException();
                }
                doctorId = Integer.toString(parsedDoctorId);
            } catch (NumberFormatException e) {
                doctorId = "";
                selectionError = "Please choose a valid doctor.";
            }
        }

        String rescheduleId = request.getParameter("reschedule_appointment_id");
        if (rescheduleId != null && !rescheduleId.trim().isEmpty()) {
            try {
                int parsedAppointmentId = Integer.parseInt(rescheduleId.trim());
                if (parsedAppointmentId <= 0) {
                    throw new NumberFormatException();
                }
                rescheduleId = Integer.toString(parsedAppointmentId);
            } catch (NumberFormatException e) {
                rescheduleId = "";
                selectionError = "Please choose a valid appointment to reschedule.";
            }
        } else {
            rescheduleId = "";
        }

        try {
            ApiHelper helper = new ApiHelper();
            String doctorsJson = helper.getResponse("/api/doctors", 5002);
            String slotsJson = "[]";

            if (selectionError == null && !doctorId.isEmpty()) {
                String endpoint = "/api/doctors/" + doctorId
                        + "/slots?date=" + date;
                slotsJson = helper.getResponse(endpoint, 5002);
            }

            request.setAttribute("doctorsJson", doctorsJson);
            request.setAttribute("slotsJson", slotsJson);
            request.setAttribute("doctorId", doctorId);
            request.setAttribute("date", date);
            request.setAttribute("selectionError", selectionError);
            request.setAttribute("rescheduleAppointmentId", rescheduleId);
            request.setAttribute("rescheduleReason",
                    rescheduleId.isEmpty() ? "" : request.getParameter("reason"));
            request.getRequestDispatcher("/html/slots.jsp")
                    .forward(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }
    }
}
