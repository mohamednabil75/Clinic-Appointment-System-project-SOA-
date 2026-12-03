package controller;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        String specialty = request.getParameter("specialty");
        String endpoint = "/api/doctors";

        if (specialty != null && !specialty.trim().isEmpty()) {
            endpoint += "?specialty="
                    + URLEncoder.encode(specialty.trim(), StandardCharsets.UTF_8);
        } else {
            specialty = "";
        }

        try {
            ApiHelper helper = new ApiHelper();
            String apiResponseBody = helper.getResponse(endpoint, 5002);

            request.setAttribute("doctorsJson", apiResponseBody);
            request.setAttribute("specialty", specialty);
            request.getRequestDispatcher("/html/doctor.jsp")
                    .forward(request, response);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }
    }
}
