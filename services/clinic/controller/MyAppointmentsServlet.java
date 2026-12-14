package controller;

import java.io.IOException;
import java.net.http.HttpResponse;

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
}
