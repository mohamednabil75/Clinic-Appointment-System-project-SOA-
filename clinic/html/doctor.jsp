<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Doctor dashboard - MediBook-7</title>
<link rel="stylesheet" href="<%= request.getContextPath() %>/html/style.css">
<style>
  .dashboard-page { max-width: 1000px; }
  .dashboard-intro { color: #53615f; margin-top: -6px; margin-bottom: 20px; }
  .dashboard-filter { display: grid; grid-template-columns: 1fr 1fr auto; gap: 16px; align-items: end; }
  .dashboard-filter label { margin-bottom: 0; }
  .dashboard-filter button { min-height: 39px; }
  .action-message { min-height: 1.4em; margin: 12px 0; }
  .status-pill { display: inline-block; padding: 4px 9px; border-radius: 12px; background: #edf2f1; }
  @media (max-width: 640px) {
    .dashboard-filter { grid-template-columns: 1fr; }
  }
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
<% } else { %>
  <a href="<%= request.getContextPath() %>/Login">Log in</a>
<% } %>
</header>

<main class="dashboard-page">
  <h1>Doctor dashboard</h1>
  <p class="dashboard-intro">Choose a doctor and date to review appointments and mark confirmed visits as completed.</p>

  <form class="box dashboard-filter" method="get" action="<%= request.getContextPath() %>/doctor-dashboard">
    <label for="doctor-id">Doctor
      <select id="doctor-id" name="doctor_id" required>
        <option value="">Choose a doctor</option>
      </select>
    </label>
    <label for="appointment-date">Date
      <input id="appointment-date" type="date" name="date" required
             value="<%= request.getAttribute("date") == null ? "" : request.getAttribute("date") %>">
    </label>
    <button type="submit">Show appointments</button>
  </form>

<% if (request.getAttribute("selectionError") != null) { %>
  <p class="error"><%= request.getAttribute("selectionError") %></p>
<% } %>

  <p id="dashboard-message" class="error" role="status" aria-live="polite"></p>
  <p id="action-message" class="action-message" role="status" aria-live="polite"></p>
  <table>
    <thead>
      <tr><th>Appointment</th><th>Patient</th><th>Time</th><th>Status</th><th>Action</th></tr>
    </thead>
    <tbody id="appointments-list">
      <tr><td colspan="5">Choose a doctor and date to see appointments.</td></tr>
    </tbody>
  </table>

  <textarea id="doctors-data" hidden style="display:none"><%= request.getAttribute("doctorsJson") == null ? "[]" :
          request.getAttribute("doctorsJson").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
  <textarea id="appointments-data" hidden style="display:none"><%= request.getAttribute("appointmentsJson") == null ? "[]" :
          request.getAttribute("appointmentsJson").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
  <input id="appointments-error" type="hidden"
         value="<%= request.getAttribute("appointmentsError") == null ? "" :
                 request.getAttribute("appointmentsError").toString()
                         .replace("&", "&amp;").replace("\"", "&quot;")
                         .replace("<", "&lt;").replace(">", "&gt;") %>">
  <input id="doctors-error" type="hidden"
         value="<%= request.getAttribute("doctorsError") == null ? "" :
                 request.getAttribute("doctorsError").toString()
                         .replace("&", "&amp;").replace("\"", "&quot;")
                         .replace("<", "&lt;").replace(">", "&gt;") %>">
</main>

<script>
  const doctorSelect = document.getElementById("doctor-id");
  const selectedDoctorId = "<%= request.getAttribute("doctorId") == null ? "" : request.getAttribute("doctorId") %>";
  const selectedDate = "<%= request.getAttribute("date") == null ? "" : request.getAttribute("date") %>";
  const appointmentsHttpStatus = Number("<%= request.getAttribute("appointmentsHttpStatus") == null ? "200" : request.getAttribute("appointmentsHttpStatus") %>");
  const appointmentsList = document.getElementById("appointments-list");
  const dashboardMessage = document.getElementById("dashboard-message");
  const actionMessage = document.getElementById("action-message");
  const dashboardUrl = "<%= request.getContextPath() %>/doctor-dashboard";

  function parseJson(elementId) {
    return JSON.parse(document.getElementById(elementId).value);
  }

  function responseError(value, fallback) {
    if (value && value.error && value.error.message) {
      return String(value.error.message);
    }
    return fallback;
  }

  function showMessage(message) {
    appointmentsList.replaceChildren();
    const row = appointmentsList.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 5;
    cell.textContent = message;
  }

  function addCell(row, value) {
    const cell = row.insertCell();
    cell.textContent = value == null ? "" : String(value);
    return cell;
  }

  function createCompletionForm(appointmentId) {
    const form = document.createElement("form");
    form.method = "post";
    form.action = dashboardUrl;

    [
      ["appointment_id", appointmentId],
      ["doctor_id", selectedDoctorId],
      ["date", selectedDate]
    ].forEach(function (entry) {
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = entry[0];
      input.value = entry[1];
      form.appendChild(input);
    });

    const button = document.createElement("button");
    button.type = "submit";
    button.textContent = "Mark completed";
    form.appendChild(button);
    return form;
  }

  try {
    const doctors = parseJson("doctors-data");
    if (!Array.isArray(doctors)) {
      throw new Error(responseError(doctors, "Unable to load doctors."));
    }
    doctors.forEach(function (doctor) {
      const option = document.createElement("option");
      option.value = String(doctor.doctor_id);
      option.textContent = String(doctor.name || "Doctor") + " (" + String(doctor.specialty || "") + ")";
      option.selected = option.value === selectedDoctorId;
      doctorSelect.appendChild(option);
    });
    if (document.getElementById("doctors-error").value) {
      dashboardMessage.textContent = document.getElementById("doctors-error").value;
    }
  } catch (error) {
    doctorSelect.disabled = true;
    dashboardMessage.textContent =
      document.getElementById("doctors-error").value || error.message;
  }

  if (selectedDoctorId && selectedDate) {
    try {
      const appointmentResponse = parseJson("appointments-data");
      if (appointmentsHttpStatus < 200 || appointmentsHttpStatus >= 300) {
        throw new Error(responseError(
          appointmentResponse,
          "Appointment service returned HTTP " + appointmentsHttpStatus + "."
        ));
      }
      if (appointmentResponse && appointmentResponse.error) {
        throw new Error(responseError(appointmentResponse, "Unable to load appointments."));
      }

      const appointments = Array.isArray(appointmentResponse)
        ? appointmentResponse
        : appointmentResponse && Array.isArray(appointmentResponse.appointments)
          ? appointmentResponse.appointments
          : null;

      if (!appointments) {
        throw new Error("Unexpected appointments response.");
      }

      if (appointments.length === 0) {
        showMessage("No appointments found for this doctor and date.");
      } else {
        appointmentsList.replaceChildren();
        appointments.forEach(function (appointment) {
          const row = appointmentsList.insertRow();
          addCell(row, appointment.appointment_id);

          const patientName = appointment.patient_name
            || appointment.patientName
            || (appointment.patient && appointment.patient.name)
            || (typeof appointment.patient === "string" ? appointment.patient : "")
            || appointment.patient_id
            || "";
          addCell(row, patientName);

          const slot = appointment.slot || {};
          addCell(row, appointment.start_time || slot.start_time || "");

          const status = String(appointment.status || "UNKNOWN").toUpperCase();
          const statusCell = addCell(row, status);
          statusCell.textContent = status;

          const actionCell = row.insertCell();
          if (status === "CONFIRMED" && appointment.appointment_id != null) {
            const form = createCompletionForm(appointment.appointment_id);
            form.addEventListener("submit", async function (event) {
              event.preventDefault();
              const button = form.querySelector("button");
              button.disabled = true;
              actionMessage.className = "action-message";
              actionMessage.textContent = "Updating appointment...";

              try {
                const formBody = new URLSearchParams(new FormData(form));
                const response = await fetch(form.action, {
                  method: "POST",
                  headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
                  body: formBody.toString()
                });
                const result = await response.json();
                if (!response.ok) {
                  throw new Error(responseError(result, "Unable to complete appointment."));
                }
                if (String(result.status || "").toUpperCase() !== "COMPLETED") {
                  throw new Error("The service did not confirm the appointment status.");
                }

                statusCell.textContent = result.status;
                actionCell.textContent = "Completed";
                actionMessage.className = "ok action-message";
                actionMessage.textContent = "Appointment marked as completed.";
              } catch (error) {
                button.disabled = false;
                actionMessage.className = "error action-message";
                actionMessage.textContent = error.message || "Unable to complete appointment.";
              }
            });
            actionCell.appendChild(form);
          } else {
            actionCell.textContent = "-";
          }
        });
      }
    } catch (error) {
      showMessage(document.getElementById("appointments-error").value || error.message);
    }
  }
</script>
</body>
</html>
