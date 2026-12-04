package controller;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.net.http.HttpResponse;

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

        String apiResponseBody;
        try {
            ApiHelper helper = new ApiHelper();
            HttpResponse<String> apiResponse = helper.getHttpResponse(endpoint, 5002);

            apiResponseBody = apiResponse.body();
            if (apiResponse.statusCode() < 200 || apiResponse.statusCode() >= 300) {
                request.setAttribute("doctorsError",
                        "Doctor service returned HTTP " + apiResponse.statusCode() + ".");
            }
        } catch (IOException e) {
            apiResponseBody = "[]";
            request.setAttribute("doctorsError",
                    "This service is temporarily unavailable, please try again");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }

        request.setAttribute("doctorsJson", apiResponseBody);
        request.setAttribute("specialty", specialty);
        request.getRequestDispatcher("/html/index.jsp")
                .forward(request, response);
    }
}
