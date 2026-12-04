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
<h1>Doctors</h1>
<form method="get" action="<%= request.getContextPath() %>/doctors" class="box">
  <label>Filter by specialty
    <select name="specialty">
      <option value="">All</option>
      <option>Cardiology</option>
      <option>ENT</option>
      <option>Dermatology</option>
      <option>Pediatrics</option>
      <option>Dentistry</option>
    </select>
  </label>
  <button type="submit">Filter</button>
</form>
<table>
  <tr><th>Doctor</th><th>Specialty</th><th>Fee</th><th>Room</th></tr>
  <tr><td>Dr. Mona Khaled <a class="btn" href="<%= request.getContextPath() %>/slots?doctor_id=1&amp;date=2026-12-27">Show slots</a></td><td>Cardiology</td><td>600.00 EGP</td><td>A-101</td></tr>
  <tr><td>Dr. Hany Fawzy <a class="btn" href="<%= request.getContextPath() %>/slots?doctor_id=2&amp;date=2026-12-27">Show slots</a></td><td>ENT</td><td>350.00 EGP</td><td>A-102</td></tr>
  <tr><td>Dr. Salma Adel <a class="btn" href="<%= request.getContextPath() %>/slots?doctor_id=3&amp;date=2026-12-27">Show slots</a></td><td>Dermatology</td><td>400.00 EGP</td><td>B-201</td></tr>
  <tr><td>Dr. Omar Nabil <a class="btn" href="<%= request.getContextPath() %>/slots?doctor_id=4&amp;date=2026-12-27">Show slots</a></td><td>Pediatrics</td><td>300.00 EGP</td><td>B-202</td></tr>
  <tr><td>Dr. Laila Samir <a class="btn" href="<%= request.getContextPath() %>/slots?doctor_id=5&amp;date=2026-12-27">Show slots</a></td><td>Dentistry</td><td>250.00 EGP</td><td>C-301</td></tr>
</table>
</main>
</body>
</html>
