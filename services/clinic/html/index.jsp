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
<h1>Doctors</h1>
<form method="get" action="doctors" class="box">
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
  <tr><th>Name</th><th>Specialty</th><th>Fee</th><th>Room</th><th></th></tr>
  <tr><td>Dr. Mona Khaled</td><td>Cardiology</td><td>600.00 EGP</td><td>A-101</td><td><a class="btn" href="slots.html">See slots</a></td></tr>
  <tr><td>Dr. Hany Fawzy</td><td>ENT</td><td>350.00 EGP</td><td>A-102</td><td><a class="btn" href="slots.html">See slots</a></td></tr>
  <tr><td>Dr. Salma Adel</td><td>Dermatology</td><td>400.00 EGP</td><td>B-201</td><td><a class="btn" href="slots.html">See slots</a></td></tr>
  <tr><td>Dr. Omar Nabil</td><td>Pediatrics</td><td>300.00 EGP</td><td>B-202</td><td><a class="btn" href="slots.html">See slots</a></td></tr>
  <tr><td>Dr. Laila Samir</td><td>Dentistry</td><td>250.00 EGP</td><td>C-301</td><td><a class="btn" href="slots.html">See slots</a></td></tr>
</table>
</main>
</body>
</html>
