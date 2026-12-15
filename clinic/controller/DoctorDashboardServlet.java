package controller;

import java.io.IOException;
import java.net.URLEncoder;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/doctor-dashboard")
public class DoctorDashboardServlet extends HttpServlet {

    private static final String SERVICE_UNAVAILABLE =
            "{\"error\":{\"message\":\"This service is temporarily unavailable, please try again\"}}";

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        String doctorId = request.getParameter("doctor_id");
        doctorId = doctorId == null ? "" : doctorId.trim();

        String date = request.getParameter("date");
        date = date == null || date.trim().isEmpty()
                ? LocalDate.now().toString()
                : date.trim();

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

        String doctorsJson = "[]";
        String doctorsError = null;
        String appointmentsJson = "[]";
        String appointmentsError = null;
        int appointmentsHttpStatus = 200;

        ApiHelper helper = new ApiHelper();
        try {
            HttpResponse<String> doctorsResponse =
                    helper.getHttpResponse("/api/doctors", 5002);
            doctorsJson = doctorsResponse.body();
            if (doctorsResponse.statusCode() < 200
                    || doctorsResponse.statusCode() >= 300) {
                doctorsError = "Doctor service returned HTTP "
                        + doctorsResponse.statusCode() + ".";
            }
        } catch (IOException e) {
            doctorsError = "This service is temporarily unavailable, please try again";
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }

        if (selectionError == null && !doctorId.isEmpty()) {
            String endpoint = "/api/appointments?doctor_id=" + doctorId
                    + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
            try {
                HttpResponse<String> appointmentsResponse =
                        helper.getHttpResponse(endpoint, 5001);
                appointmentsJson = appointmentsResponse.body();
                appointmentsHttpStatus = appointmentsResponse.statusCode();
            } catch (IOException e) {
                appointmentsError =
                        "This service is temporarily unavailable, please try again";
                appointmentsHttpStatus = HttpServletResponse.SC_SERVICE_UNAVAILABLE;
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new ServletException(e);
            }
        }

        request.setAttribute("doctorsJson", doctorsJson);
        request.setAttribute("doctorsError", doctorsError);
        request.setAttribute("appointmentsJson", appointmentsJson);
        request.setAttribute("appointmentsError", appointmentsError);
        request.setAttribute("appointmentsHttpStatus", appointmentsHttpStatus);
        request.setAttribute("doctorId", doctorId);
        request.setAttribute("date", date);
        request.setAttribute("selectionError", selectionError);
        request.getRequestDispatcher("/html/doctor.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");

        String appointmentId = request.getParameter("appointment_id");
        try {
            int parsedAppointmentId = Integer.parseInt(
                    appointmentId == null ? "" : appointmentId.trim());
            if (parsedAppointmentId <= 0) {
                throw new NumberFormatException();
            }
            appointmentId = Integer.toString(parsedAppointmentId);
        } catch (NumberFormatException e) {
            response.setStatus(HttpServletResponse.SC_BAD_REQUEST);
            response.getWriter().write(
                    "{\"error\":{\"message\":\"Invalid appointment ID.\"}}");
            return;
        }

        try {
            HttpResponse<String> apiResponse = new ApiHelper().putHttpResponse(
                    "/api/appointments/" + appointmentId + "/complete",
                    5001
            );
            response.setStatus(apiResponse.statusCode());
            response.getWriter().write(apiResponse.body());
        } catch (IOException e) {
            response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            response.getWriter().write(SERVICE_UNAVAILABLE);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }
    }
}
