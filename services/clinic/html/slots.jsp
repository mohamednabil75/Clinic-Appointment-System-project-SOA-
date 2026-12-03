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
  <a class="brand" href="index.html">MediBook-7</a>
  <a href="index.html">Doctors</a>
  <a href="myappointments.html">My appointments</a>
  <a href="doctor.html">Doctor dashboard</a>
<% if (session.getAttribute("patient_id") != null) { %>
    <a href="Logout">Log out</a>
<% }%>
<% if (session.getAttribute("patient_id") == null) { %>
    <a href="Login">log in</a>
<% }%>
</header>
<main>
<h1>Available slots: Dr. Mona Khaled</h1>
<p>Cardiology, room A-101</p>
<div class="box">
  <h3>2026-12-27</h3>
  <a class="slot" href="book.html">10:00</a>
  <a class="slot" href="book.html">10:30</a>
</div>
<div class="box">
  <h3>2026-12-28</h3>
  <a class="slot" href="book.html">11:00</a>
  <a class="slot" href="book.html">11:30</a>
</div>
<a href="index.html">Back to doctors</a>
</main>
</body>
</html>
