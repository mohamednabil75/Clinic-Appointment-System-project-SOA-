package controller;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
@WebServlet("/confirmation")
public class ConfirmationServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        List<String> books = new ArrayList<>();
        books.add("Java Programming");
        books.add("Python Basics");
        books.add("Databases");

        request.setAttribute("booking", books);

        request.getRequestDispatcher("/html/confirmation.jsp")
               .forward(request, response);
    }
}