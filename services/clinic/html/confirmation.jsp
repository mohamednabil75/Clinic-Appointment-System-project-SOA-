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
<h1>Booking confirmed</h1>
<div class="box">
  <p><b>Appointment number:</b> 15</p>
  <p><b>Doctor:</b> Dr. Mona Khaled</p>
  <p><b>Room:</b> A-101</p>
  <p><b>Date:</b> 2026-12-27</p>
  <p><b>Time:</b> 10:30</p>
  <p><b>Total to pay:</b> 135.00 EGP</p>
  <p class="ok">Notification: SENT</p>
</div>
<a class="btn" href="<%= request.getContextPath() %>/html/myappointments.jsp">My appointments</a>
</main>
</body>
</html>
