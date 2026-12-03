<%@ page contentType="text/html;charset=UTF-8" %>
<%@ page import="java.util.List" %>
<html>
<body>
  <h1>Books</h1>
  <%
    List<String> books = (List<String>) request.getAttribute("books");
    for (String b : books) {
  %>
    <p><%= b %></p>
  <%
    }
  %>
</body>
</html>