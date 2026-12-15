
package controller;

import java.io.IOException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

@WebServlet("/Login")
public class LoginServlet extends HttpServlet {

    private static final Pattern API_ERROR = Pattern.compile("\"error\"\\s*:");
    private static final Pattern PATIENT_ID =
            Pattern.compile("\"patient_id\"\\s*:\\s*(\\d+)");

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        request.getRequestDispatcher("/html/login.jsp")
               .forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");

        String json = request.getReader().lines()
                .collect(java.util.stream.Collectors.joining());

        try {

            ApiHelper helper = new ApiHelper();

            String apiResponseBody = helper.postResponse(
                    "/api/patients/login",
                    5004,
                    json
            );


            if (API_ERROR.matcher(apiResponseBody).find()) {
                response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
                response.getWriter().write(apiResponseBody);
                return;
            }

            Matcher patientIdMatcher = PATIENT_ID.matcher(apiResponseBody);
            if (!patientIdMatcher.find()) {
                response.setStatus(HttpServletResponse.SC_BAD_GATEWAY);
                response.getWriter().write(
                        "{\"error\":{\"message\":\"Login service returned an invalid response\"}}");
                return;
            }

            HttpSession session = request.getSession();
            session.setAttribute("patient_id", Integer.parseInt(patientIdMatcher.group(1)));

            response.getWriter().write(apiResponseBody);

        } catch (InterruptedException e) {

            Thread.currentThread().interrupt();
            throw new ServletException(e);

        }
    }
}
