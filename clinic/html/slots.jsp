<%
if ("slots".equals(request.getParameter("ajax"))) {
    response.setContentType("application/json");
    response.setCharacterEncoding("UTF-8");
    if (request.getAttribute("selectionError") != null) {
        response.setStatus(400);
        out.write("{\"error\":{\"message\":\"Please choose a valid doctor and date.\"}}");
    } else {
        Object slotsResponse = request.getAttribute("slotsJson");
        out.write(slotsResponse == null ? "[]" : slotsResponse.toString());
    }
    return;
}
%>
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
  .quote-summary { display: none; margin: -8px 0 18px; color: #174e43; font-weight: bold; }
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
  .booking-form { margin-top: 18px; }
  .booking-form button:disabled { background: #8a9b98; cursor: not-allowed; }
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
  <p id="quote-summary" class="quote-summary" role="status" aria-live="polite"></p>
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
<% if (session.getAttribute("patient_id") != null) { %>
  <form id="booking-form" class="box booking-form" method="get"
        action="<%= request.getContextPath() %>/book">
    <input id="booking-doctor-id" type="hidden" name="doctor_id">
    <input id="booking-slot-id" type="hidden" name="slot_id">
    <input id="booking-reschedule-appointment-id" type="hidden"
           name="reschedule_appointment_id"
           value="<%= request.getAttribute("rescheduleAppointmentId") == null ? "" : request.getAttribute("rescheduleAppointmentId") %>">
    <input id="booking-reason" type="hidden" name="reason">
    <input id="booking-date" type="hidden" name="date">
    <input id="booking-start-time" type="hidden" name="start_time">
    <input id="booking-doctor-name" type="hidden" name="doctor_name">
    <input id="booking-specialty" type="hidden" name="specialty">
    <input id="booking-room" type="hidden" name="room">
    <button id="booking-button" type="submit" disabled>Book selected time</button>
  </form>
<% } else { %>
  <p class="box">Please <a href="<%= request.getContextPath() %>/Login">log in</a> to book an appointment.</p>
<% } %>

  <textarea id="reschedule-reason-data" hidden style="display: none"><%= request.getAttribute("rescheduleReason") == null ? "" :
          request.getAttribute("rescheduleReason").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
  <textarea id="doctors-data" hidden style="display: none"><%= request.getAttribute("doctorsJson") == null ? "[]" :
          request.getAttribute("doctorsJson").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
  <textarea id="slots-data" hidden style="display: none"><%= request.getAttribute("slotsJson") == null ? "[]" :
          request.getAttribute("slotsJson").toString()
                  .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
</main>
<script>
  const doctorSelect = document.getElementById("doctor-id");
  const dateInput = document.getElementById("slot-date");
  let selectedDoctorId = "<%= request.getAttribute("doctorId") == null ? "" : request.getAttribute("doctorId") %>";
  let selectedDate = "<%= request.getAttribute("date") == null ? "" : request.getAttribute("date") %>";
  const slotsAjaxUrl = "<%= request.getContextPath() %>/slots";
  const quoteAjaxUrl = "<%= request.getContextPath() %>/quote";
  const isLoggedIn = <%= session.getAttribute("patient_id") != null %>;
  const slotsList = document.getElementById("slots-list");
  const slotsDate = document.getElementById("slots-date");
  const slotCount = document.getElementById("slot-count");
  const doctorSummary = document.getElementById("doctor-summary");
  const quoteSummary = document.getElementById("quote-summary");
  const selectedSlotMessage = document.getElementById("selected-slot");
  const bookingForm = document.getElementById("booking-form");
  const bookingButton = document.getElementById("booking-button");
  const rescheduleReason = document.getElementById("reschedule-reason-data").value;
  let doctors = [];
  let selectedDoctor = null;
  let slotsRequestId = 0;
  let quoteRequestId = 0;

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

  function clearSlotSelection() {
    selectedSlotMessage.textContent = "";
    selectedSlotMessage.style.display = "none";
    if (bookingForm) {
      bookingButton.disabled = true;
      [
        "booking-doctor-id",
        "booking-slot-id",
        "booking-date",
        "booking-start-time",
        "booking-doctor-name",
        "booking-specialty",
        "booking-room"
      ].forEach(function (id) {
        document.getElementById(id).value = "";
      });
    }
  }

  function updateDoctorSummary(doctorId) {
    selectedDoctor = doctors.find(function (doctor) {
      return String(doctor.doctor_id) === doctorId;
    });
    if (selectedDoctor) {
      doctorSummary.textContent = [
        selectedDoctor.name,
        selectedDoctor.specialty,
        selectedDoctor.room ? "Room " + selectedDoctor.room : ""
      ].filter(Boolean).join(" \u00b7 ");
      doctorSummary.style.display = "block";
    } else {
      doctorSummary.textContent = "";
      doctorSummary.style.display = "none";
    }
  }

  async function loadDoctorQuote(doctorId) {
    const requestId = ++quoteRequestId;
    quoteSummary.style.display = "block";
    if (!doctorId) {
      quoteSummary.textContent = "";
      quoteSummary.style.display = "none";
      return;
    }
    if (!isLoggedIn) {
      quoteSummary.textContent = "Log in to see the estimated total.";
      return;
    }

    quoteSummary.textContent = "Calculating estimated total...";
    try {
      const query = new URLSearchParams({ doctor_id: doctorId });
      const response = await fetch(quoteAjaxUrl + "?" + query.toString(), {
        headers: { "Accept": "application/json" }
      });
      const responseText = await response.text();
      let result;
      try {
        result = responseText ? JSON.parse(responseText) : {};
      } catch (error) {
        throw new Error("Unexpected response while calculating the price.");
      }

      if (!response.ok) {
        const apiError = result && result.error && result.error.message;
        throw new Error(apiError || "Unable to calculate the price.");
      }
      if (requestId !== quoteRequestId) {
        return;
      }
      const total = Number(result.total);
      if (!Number.isFinite(total)) {
        throw new Error("The price service returned an invalid total.");
      }
      quoteSummary.textContent = "Estimated total: " + total.toFixed(2) + " EGP";
    } catch (error) {
      if (requestId === quoteRequestId) {
        quoteSummary.textContent =
          error.message || "Unable to calculate the price.";
      }
    }
  }

  function renderAvailableSlots(slots, doctorId, date) {
    if (!Array.isArray(slots)) {
      throw new Error("Unexpected slots response.");
    }

    slotsDate.textContent = date ? "For " + date : "Choose a doctor and date first.";
    clearSlotSelection();
    const availableSlots = slots.filter(function (slot) {
      return String(slot.doctor_id) === doctorId
        && String(slot.status).toUpperCase() === "AVAILABLE";
    });

    slotCount.textContent = availableSlots.length + " available";
    if (availableSlots.length === 0) {
      showEmptyState("No available times for this doctor and date. Try another date.");
      return;
    }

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
        if (bookingForm) {
          document.getElementById("booking-doctor-id").value = doctorId;
          document.getElementById("booking-slot-id").value = String(slot.slot_id);
          document.getElementById("booking-reason").value = rescheduleReason;
          document.getElementById("booking-date").value = date;
          document.getElementById("booking-start-time").value = slot.start_time;
          document.getElementById("booking-doctor-name").value =
            selectedDoctor ? selectedDoctor.name : "";
          document.getElementById("booking-specialty").value =
            selectedDoctor ? selectedDoctor.specialty : "";
          document.getElementById("booking-room").value =
            selectedDoctor ? selectedDoctor.room : "";
          bookingButton.disabled = false;
        }
      });
      slotsList.appendChild(button);
    });
  }

  async function loadAvailableSlots() {
    selectedDoctorId = doctorSelect.value;
    selectedDate = dateInput.value;
    updateDoctorSummary(selectedDoctorId);
    clearSlotSelection();
    const requestId = ++slotsRequestId;

    if (!selectedDoctorId || !selectedDate) {
      slotCount.textContent = "";
      showEmptyState("Choose a doctor and date to load times.");
      slotsDate.textContent = "Choose a doctor and date first.";
      return;
    }

    slotsDate.textContent = "For " + selectedDate;
    slotCount.textContent = "";
    showEmptyState("Loading available times...");
    slotsList.setAttribute("aria-busy", "true");

    const query = new URLSearchParams({
      ajax: "slots",
      doctor_id: selectedDoctorId,
      date: selectedDate
    });
    try {
      const response = await fetch(slotsAjaxUrl + "?" + query.toString(), {
        headers: { "Accept": "application/json" }
      });
      const responseText = await response.text();
      let result;
      try {
        result = responseText ? JSON.parse(responseText) : [];
      } catch (error) {
        throw new Error("Unexpected response while loading available times.");
      }

      if (!response.ok) {
        const apiError = result && result.error && result.error.message;
        throw new Error(apiError || "Unable to load available times.");
      }
      if (requestId === slotsRequestId) {
        renderAvailableSlots(result, selectedDoctorId, selectedDate);
      }
    } catch (error) {
      if (requestId === slotsRequestId) {
        slotCount.textContent = "";
        showEmptyState(error.message || "Unable to load available times.");
      }
    } finally {
      if (requestId === slotsRequestId) {
        slotsList.removeAttribute("aria-busy");
      }
    }
  }

  try {
    doctors = parseJson("doctors-data");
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

    updateDoctorSummary(selectedDoctorId);
  } catch (error) {
    doctorSelect.disabled = true;
    showEmptyState("Unable to load doctors.");
  }

  try {
    const initialSlots = parseJson("slots-data");
    if (selectedDoctorId && selectedDate) {
      renderAvailableSlots(initialSlots, selectedDoctorId, selectedDate);
    } else {
      showEmptyState("Choose a doctor and date to load times.");
    }
  } catch (error) {
    slotCount.textContent = "";
    showEmptyState("Unable to load available times.");
  }

  doctorSelect.addEventListener("change", loadAvailableSlots);
  doctorSelect.addEventListener("change", function () {
    loadDoctorQuote(doctorSelect.value);
  });
  dateInput.addEventListener("change", loadAvailableSlots);
  if (selectedDoctorId) {
    loadDoctorQuote(selectedDoctorId);
  }
</script>
</body>
</html>
