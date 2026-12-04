<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MediBook-7</title>
<link rel="stylesheet" href="http://localhost:8080/clinic/html/style.css">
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
<h1>Book appointment</h1>
<div class="box">
  <p><b>Doctor:</b> Dr. Mona Khaled (Cardiology)</p>
  <p><b>Date:</b> 2026-12-27</p>
  <p><b>Time:</b> 10:30</p>
</div>
<table class="box">
  <tr><td>Consultation fee</td><td>600.00 EGP</td></tr>
  <tr><td>Loyalty discount</td><td>- 60.00 EGP</td></tr>
  <tr><td>Insurance covered (GOLD)</td><td>- 432.00 EGP</td></tr>
  <tr><td>Booking fee</td><td>27.00 EGP</td></tr>
  <tr class="total"><td>Total to pay</td><td>135.00 EGP</td></tr>
</table>
<form class="box" method="post" action="confirm">
  <input type="hidden" name="doctor_id" value="1">
  <input type="hidden" name="slot_id" value="2">
  <label>Reason for visit <textarea name="reason" rows="3"></textarea></label>
  <button type="submit">Confirm booking</button>
</form>
</main>
</body>
</html>
