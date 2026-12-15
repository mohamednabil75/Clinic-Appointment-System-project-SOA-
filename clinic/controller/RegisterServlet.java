
package controller;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/Register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        request.getRequestDispatcher("/html/register.jsp")
               .forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {
        String json = request.getReader().lines()
        .collect(java.util.stream.Collectors.joining());

        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");

        try {
            ApiHelper helper = new ApiHelper();

            String apiResponseBody = helper.postResponse(
                    "/api/patients/register",
                    5004,
                    json
            );

            response.getWriter().write(apiResponseBody);

        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }
    }

  
}
