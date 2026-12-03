<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Doctors - MediBook-7</title>
<link rel="stylesheet" href="<%= request.getContextPath() %>/html/style.css">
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
    <tr><th>Name</th><th>Specialty</th><th>Fee</th><th>Room</th></tr>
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
    const doctors = JSON.parse(doctorData);
    if (!Array.isArray(doctors)) {
      throw new Error("Unexpected doctors response");
    }

    doctorsList.replaceChildren();
    if (doctors.length === 0) {
      showMessage("No doctors found.");
    } else {
      doctors.forEach(function (doctor) {
        const row = doctorsList.insertRow();
        addCell(row, doctor.name);
        addCell(row, doctor.specialty);

        const fee = Number(doctor.consultation_fee);
        addCell(row, Number.isFinite(fee) ? fee.toFixed(2) + " EGP" : doctor.consultation_fee);
        addCell(row, doctor.room);
      });
    }
  } catch (error) {
    doctorsList.replaceChildren();
    showMessage("Unable to display doctor information.");
  }
</script>
</body>
</html>
