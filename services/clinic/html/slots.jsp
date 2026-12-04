<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Available slots - MediBook-7</title>
<link rel="stylesheet" href="<%= request.getContextPath() %>/html/style.css">
<style>
  .slots-page { max-width: 960px; }
  .back-link { display: inline-block; margin-bottom: 18px; color: #0e5a58; text-decoration: none; }
  .page-heading { margin-bottom: 22px; }
  .page-heading h1 { margin: 4px 0 8px; }
  .page-heading p { color: #53615f; margin: 0; }
  .eyebrow { color: #0e5a58; font-size: 12px; font-weight: bold; letter-spacing: 1.2px; }
  .slots-search { display: grid; grid-template-columns: 1fr 1fr auto; gap: 16px; align-items: end; }
  .slots-search label { margin-bottom: 0; }
  .slots-search button { min-height: 39px; }
  .doctor-summary { display: none; background: #e4f5ee; border-radius: 8px; padding: 14px 18px; margin: 18px 0; color: #174e43; }
  .slots-panel { background: white; border: 1px solid #ccd8d6; border-radius: 8px; padding: 20px; margin-top: 18px; }
  .slots-panel-header { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 18px; }
  .slots-panel-header h2 { margin: 0 0 5px; font-size: 20px; }
  .slots-panel-header p { margin: 0; color: #53615f; }
  .slot-count { background: #e4f5ee; border-radius: 20px; color: #174e43; padding: 6px 12px; font-size: 13px; white-space: nowrap; }
  .slot-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(135px, 1fr)); gap: 12px; }
  .slot-card { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; width: 100%; padding: 15px; background: #fff; border: 1px solid #b8d3cd; border-radius: 8px; color: #174e43; text-align: left; transition: background .15s, border-color .15s, transform .15s; }
  .slot-card:hover { background: #f0faf7; border-color: #0e5a58; transform: translateY(-1px); }
  .slot-card[aria-pressed="true"] { background: #d9efea; border-color: #0e5a58; }
  .slot-time { font-size: 20px; font-weight: bold; }
  .slot-status { color: #39705f; font-size: 12px; }
  .empty-state { color: #53615f; margin: 0; padding: 16px 0; }
  .selection-message { display: none; margin-top: 16px; }
  @media (max-width: 640px) {
    .slots-search { grid-template-columns: 1fr; }
    .slots-panel-header { align-items: flex-start; flex-direction: column; }
  }
</style>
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
    <a href="<%= request.getContextPath() %>/Login">Log in</a>
<% }%>
</header>

<main class="slots-page">
  <a class="back-link" href="<%= request.getContextPath() %>/doctors">&larr; Back to doctors</a>
  <div class="page-heading">
    <div class="eyebrow">APPOINTMENTS</div>
    <h1>Choose an available time</h1>
    <p>Select a doctor and date to see available appointment times.</p>
  </div>

  <form class="box slots-search" method="get" action="<%= request.getContextPath() %>/slots">
    <label for="doctor-id">Doctor
      <select id="doctor-id" name="doctor_id" required>
        <option value="">Choose a doctor</option>
      </select>
    </label>
    <label for="slot-date">Date
      <input id="slot-date" type="date" name="date" required
             value="<%= request.getAttribute("date") == null ? "" : request.getAttribute("date") %>">
    </label>
    <button type="submit">Find times</button>
  </form>

<% if (request.getAttribute("selectionError") != null) { %>
  <p class="error"><%= request.getAttribute("selectionError") %></p>
<% } %>
  <div id="doctor-summary" class="doctor-summary"></div>
  <section class="slots-panel" aria-live="polite">
    <div class="slots-panel-header">
      <div>
        <h2>Available times</h2>
        <p id="slots-date">Choose a doctor and date first.</p>
      </div>
      <span id="slot-count" class="slot-count"></span>
    </div>
    <div id="slots-list" class="slot-grid">
      <p class="empty-state">Choose a doctor and date to load times.</p>
    </div>
  </section>
  <p id="selected-slot" class="ok selection-message" role="status" aria-live="polite"></p>

  <textarea id="doctors-data" hidden style="display: none"><%= request.getAttribute("doctorsJson") == null ? "[]" :
          request.getAttribute("doctorsJson").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
  <textarea id="slots-data" hidden style="display: none"><%= request.getAttribute("slotsJson") == null ? "[]" :
          request.getAttribute("slotsJson").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
</main>
<script>
  const doctorSelect = document.getElementById("doctor-id");
  const selectedDoctorId = "<%= request.getAttribute("doctorId") == null ? "" : request.getAttribute("doctorId") %>";
  const selectedDate = "<%= request.getAttribute("date") == null ? "" : request.getAttribute("date") %>";
  const slotsList = document.getElementById("slots-list");
  const slotsDate = document.getElementById("slots-date");
  const slotCount = document.getElementById("slot-count");
  const doctorSummary = document.getElementById("doctor-summary");
  const selectedSlotMessage = document.getElementById("selected-slot");

  function parseJson(elementId) {
    return JSON.parse(document.getElementById(elementId).value);
  }

  function showEmptyState(message) {
    slotsList.replaceChildren();
    const emptyState = document.createElement("p");
    emptyState.className = "empty-state";
    emptyState.textContent = message;
    slotsList.appendChild(emptyState);
  }

  try {
    const doctors = parseJson("doctors-data");
    if (!Array.isArray(doctors)) {
      throw new Error("Unexpected doctors response");
    }

    doctors.forEach(function (doctor) {
      const option = document.createElement("option");
      option.value = String(doctor.doctor_id);
      option.textContent = doctor.name + " (" + doctor.specialty + ")";
      option.selected = option.value === selectedDoctorId;
      doctorSelect.appendChild(option);
    });

    const selectedDoctor = doctors.find(function (doctor) {
      return String(doctor.doctor_id) === selectedDoctorId;
    });
    if (selectedDoctor) {
      doctorSummary.textContent = [
        selectedDoctor.name,
        selectedDoctor.specialty,
        selectedDoctor.room ? "Room " + selectedDoctor.room : ""
      ].filter(Boolean).join(" \u00b7 ");
      doctorSummary.style.display = "block";
    }
  } catch (error) {
    doctorSelect.disabled = true;
    showEmptyState("Unable to load doctors.");
  }

  if (selectedDoctorId && selectedDate) {
    slotsDate.textContent = "For " + selectedDate;
  }

  try {
    const slots = parseJson("slots-data");
    if (!Array.isArray(slots)) {
      throw new Error("Unexpected slots response");
    }

    if (selectedDoctorId) {
      const availableSlots = slots.filter(function (slot) {
        return String(slot.status).toUpperCase() === "AVAILABLE";
      });

      slotCount.textContent = availableSlots.length + " available";
      if (availableSlots.length === 0) {
        showEmptyState("No available times for this doctor and date. Try another date.");
      } else {
        slotsList.replaceChildren();
        availableSlots.forEach(function (slot) {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "slot-card";
          button.setAttribute("aria-pressed", "false");

          const time = document.createElement("span");
          time.className = "slot-time";
          time.textContent = slot.start_time;
          button.appendChild(time);

          const status = document.createElement("span");
          status.className = "slot-status";
          status.textContent = "Available";
          button.appendChild(status);

          button.addEventListener("click", function () {
            slotsList.querySelectorAll(".slot-card").forEach(function (otherSlot) {
              otherSlot.setAttribute("aria-pressed", "false");
            });
            button.setAttribute("aria-pressed", "true");
            selectedSlotMessage.textContent =
              "Selected " + slot.start_time + " (slot " + slot.slot_id + ").";
            selectedSlotMessage.style.display = "block";
          });
          slotsList.appendChild(button);
        });
      }
    }
  } catch (error) {
    slotCount.textContent = "";
    showEmptyState("Unable to load available times.");
  }
</script>
</body>
</html>
