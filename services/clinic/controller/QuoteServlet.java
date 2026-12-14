package controller;

import java.io.IOException;
import java.net.http.HttpResponse;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {
        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");
        response.setHeader("Cache-Control", "no-store");

        HttpSession session = request.getSession(false);
        Object patientIdAttribute = session == null
                ? null : session.getAttribute("patient_id");
        int patientId;
        try {
            patientId = parsePositiveId(
                    patientIdAttribute == null ? null : patientIdAttribute.toString());
        } catch (NumberFormatException e) {
            writeError(response, HttpServletResponse.SC_UNAUTHORIZED,
                    "Please log in to view the price.");
            return;
        }

        int doctorId;
        try {
            doctorId = parsePositiveId(request.getParameter("doctor_id"));
        } catch (NumberFormatException e) {
            writeError(response, HttpServletResponse.SC_BAD_REQUEST,
                    "Choose a valid doctor.");
            return;
        }

        String quoteJson = "{\"patient_id\":" + patientId
                + ",\"doctor_id\":" + doctorId + "}";
        try {
            HttpResponse<String> quoteResponse = new ApiHelper().postHttpResponse(
                    "/api/billing/quote", 5003, quoteJson);
            response.setStatus(quoteResponse.statusCode());
            response.getWriter().write(quoteResponse.body());
        } catch (IOException e) {
            writeError(response, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                    "Price service is temporarily unavailable. Please try again.");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServletException(e);
        }
    }

    private int parsePositiveId(String value) {
        int id = Integer.parseInt(value == null ? "" : value.trim());
        if (id <= 0) {
            throw new NumberFormatException();
        }
        return id;
    }

    private void writeError(HttpServletResponse response, int status, String message)
            throws IOException {
        response.setStatus(status);
        response.getWriter().write(
                "{\"error\":{\"message\":\"" + message + "\"}}");
    }
}
