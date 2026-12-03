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
<h1>Error</h1>
<div class="box">
  <p class="error">This service is temporarily unavailable, please try again</p>
  <a class="btn" href="index.html">Back to doctors</a>
</div>
</main>
</body>
</html>
