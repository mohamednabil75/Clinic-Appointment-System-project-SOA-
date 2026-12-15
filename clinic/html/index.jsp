<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%
if (request.getAttribute("doctorsJson") == null) {
    response.sendRedirect(request.getContextPath() + "/doctors");
} else {
%>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Doctors - MediBook-7</title>
<link rel="stylesheet" href="<%= request.getContextPath() %>/html/style.css">
<style>
  .doctor-name-cell { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .slot-link { font-size: 13px; padding: 7px 11px; }
  .page-intro { color: #53615f; margin-top: -6px; margin-bottom: 20px; }
</style>
</head>
<body>
<header>
  <a class="brand" href="<%= request.getContextPath() %>/doctors">MediBook-7</a>
  <a href="<%= request.getContextPath() %>/doctors">Doctors</a>
  <a href="<%= request.getContextPath() %>/doctor-dashboard">Doctor dashboard</a>
  <a href="<%= request.getContextPath() %>/html/myappointments.jsp">My appointments</a>
<% if (session.getAttribute("patient_id") != null) { %>
    <a href="<%= request.getContextPath() %>/Logout">Log out</a>
<% }%>
<% if (session.getAttribute("patient_id") == null) { %>
    <a href="<%= request.getContextPath() %>/Login">Log in</a>
    <a href="<%= request.getContextPath() %>/Register">Register</a>
<% }%>
</header>

<main>
<h1>Find a doctor</h1>
<p class="page-intro">Choose a doctor to see their available appointment times.</p>
<form class="box" method="get" action="<%= request.getContextPath() %>/doctors">
  <label for="specialty">Filter by specialty (optional)</label>
  <input id="specialty" type="text" name="specialty"
         value="<%= request.getAttribute("specialty") == null ? "" :
                 request.getAttribute("specialty").toString()
                         .replace("&", "&amp;").replace("\"", "&quot;")
                         .replace("<", "&lt;").replace(">", "&gt;") %>">
  <button type="submit">Filter</button>
</form>
<table>
  <thead>
    <tr><th>Doctor</th><th>Specialty</th><th>Fee</th><th>Room</th></tr>
  </thead>
  <tbody id="doctors-list">
    <tr><td colspan="4">Loading doctors...</td></tr>
  </tbody>
</table>
<textarea id="doctor-data" hidden style="display: none"><%= request.getAttribute("doctorsJson") == null ? "[]" :
        request.getAttribute("doctorsJson").toString()
                .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
</main>
<script>
  const doctorsList = document.getElementById("doctors-list");
  const doctorData = document.getElementById("doctor-data").value;
  const slotsUrl = "<%= request.getContextPath() %>/slots";
  const doctorsError = "<%= request.getAttribute("doctorsError") == null ? "" : request.getAttribute("doctorsError") %>";

  function showMessage(message) {
    const row = doctorsList.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 4;
    cell.textContent = message;
  }

  function addCell(row, value) {
    const cell = row.insertCell();
    cell.textContent = value == null ? "" : String(value);
  }

  try {
    if (doctorsError) {
      throw new Error(doctorsError);
    }
    const doctors = JSON.parse(doctorData);
    if (!Array.isArray(doctors)) {
      const message = doctors && doctors.error && doctors.error.message;
      throw new Error(message || "Unexpected doctors response");
    }

    doctorsList.replaceChildren();
    if (doctors.length === 0) {
      showMessage("No doctors found.");
    } else {
      doctors.forEach(function (doctor) {
        const row = doctorsList.insertRow();
        const nameCell = row.insertCell();
        nameCell.className = "doctor-name-cell";

        const name = document.createElement("span");
        name.textContent = doctor.name == null ? "" : String(doctor.name);
        nameCell.appendChild(name);

        const showSlots = document.createElement("a");
        showSlots.className = "btn slot-link";
        showSlots.textContent = "Show slots";
        showSlots.href = slotsUrl + "?doctor_id="
          + encodeURIComponent(String(doctor.doctor_id))
          + "&date=2026-12-27";
        nameCell.appendChild(showSlots);

        addCell(row, doctor.specialty);

        const fee = Number(doctor.consultation_fee);
        addCell(row, Number.isFinite(fee) ? fee.toFixed(2) + " EGP" : doctor.consultation_fee);
        addCell(row, doctor.room);
      });
    }
  } catch (error) {
    doctorsList.replaceChildren();
    showMessage(doctorsError || error.message || "Unable to display doctor information.");
  }
</script>
</body>
</html>
<% } %>
