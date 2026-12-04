<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MediBook-7</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header>
  <a class="brand" href="<%= request.getContextPath() %>/html/index.jsp">MediBook-7</a>
  <a href="<%= request.getContextPath() %>/doctors">Doctors</a>
  <a href="<%= request.getContextPath() %>/html/myappointments.jsp">My appointments</a>
<% if (session.getAttribute("patient_id") != null) { %>
    <a href="<%= request.getContextPath() %>/Logout">Log out</a>
<% }%>
<% if (session.getAttribute("patient_id") == null) { %>
    <a href="<%= request.getContextPath() %>/Login">log in</a>
<% }%>
</header>
<main>
<h1>My appointments</h1>
<table>
  <tr><th>No.</th><th>Doctor</th><th>Date</th><th>Time</th><th>Status</th><th></th></tr>
  <tr>
    <td>15</td><td>Dr. Mona Khaled</td><td>2026-12-27</td><td>10:30</td><td>CONFIRMED</td>
    <td>
      <form method="post" action="cancel">
        <input type="hidden" name="appointment_id" value="15">
        <button type="submit" class="red">Cancel</button>
      </form>
    </td>
  </tr>
  <tr><td>12</td><td>Dr. Hany Fawzy</td><td>2026-12-28</td><td>11:00</td><td>CANCELLED</td><td></td></tr>
  <tr><td>9</td><td>Dr. Salma Adel</td><td>2026-12-20</td><td>10:00</td><td>COMPLETED</td><td></td></tr>
</table>
</main>
</body>
</html>
