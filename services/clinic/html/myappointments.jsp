<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%
if (request.getAttribute("patientId") == null) {
    response.sendRedirect(request.getContextPath() + "/myappointments");
    return;
}
String appointmentsJson = request.getAttribute("appointmentsJson") == null
        ? "[]" : request.getAttribute("appointmentsJson").toString();
String appointmentsError = request.getAttribute("appointmentsError") == null
        ? "" : request.getAttribute("appointmentsError").toString();
%>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My appointments | MediBook-7</title>
<link rel="stylesheet" href="<%= request.getContextPath() %>/html/style.css">
<style>
  body { min-height: 100vh; background: #f2f7f6; }
  header { display: flex; align-items: center; flex-wrap: wrap; gap: 12px 22px; }
  header a { margin: 0; }
  header .nav-spacer { flex: 1; }
  main { max-width: 1080px; margin: 38px auto 64px; }
  .page-heading { display: flex; align-items: end; justify-content: space-between; gap: 20px; margin-bottom: 24px; }
  .eyebrow { margin: 0 0 7px; color: #0e716c; font-size: 12px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
  h1 { margin: 0; color: #173a39; font-size: clamp(30px, 5vw, 42px); letter-spacing: -.03em; }
  .subtitle { margin: 8px 0 0; color: #647573; }
  .patient-tag { flex: 0 0 auto; padding: 9px 13px; border: 1px solid #d5e4e1; border-radius: 999px; background: #fff; color: #315451; font-size: 14px; font-weight: 700; }
  .stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-bottom: 24px; }
  .stat { min-height: 100px; padding: 18px; border: 1px solid #e0eae8; border-radius: 12px; background: #fff; box-shadow: 0 5px 16px rgba(23, 58, 57, .04); }
  .stat-label { display: block; color: #687b78; font-size: 13px; font-weight: 600; }
  .stat-value { display: block; margin-top: 8px; color: #173a39; font-size: 28px; font-weight: 750; line-height: 1; }
  .appointments-panel { padding: 22px; border: 1px solid #e0eae8; border-radius: 16px; background: #fff; box-shadow: 0 8px 26px rgba(23, 58, 57, .05); }
  .panel-heading { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
  h2 { margin: 0; color: #173a39; font-size: 20px; }
  .panel-note { margin: 0; color: #768582; font-size: 13px; }
  .appointment-list { display: grid; gap: 13px; }
  .appointment-card { padding: 18px; border: 1px solid #e3ebe9; border-radius: 12px; background: #fff; }
  .appointment-top { display: flex; justify-content: space-between; align-items: start; gap: 12px; margin-bottom: 16px; }
  .appointment-number { margin: 0; color: #213f3d; font-size: 17px; font-weight: 700; }
  .status { display: inline-flex; align-items: center; gap: 7px; padding: 6px 10px; border-radius: 999px; font-size: 11px; font-weight: 800; letter-spacing: .05em; }
  .status::before { width: 7px; height: 7px; border-radius: 50%; background: currentColor; content: ""; }
  .status-confirmed { background: #e6f5ee; color: #20734a; }
  .status-completed { background: #eaf0ff; color: #3c5da8; }
  .status-cancelled { background: #fff0ed; color: #a64c3c; }
  .status-other { background: #edf1f0; color: #536462; }
  .appointment-details { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px 20px; }
  .detail-label { display: block; margin-bottom: 5px; color: #778683; font-size: 12px; font-weight: 600; }
  .detail-value { color: #294441; font-size: 14px; overflow-wrap: anywhere; }
  .reason-detail { grid-column: 1 / -1; }
  .timestamps { display: flex; flex-wrap: wrap; gap: 6px 20px; margin-top: 16px; padding-top: 12px; border-top: 1px solid #edf1f0; color: #7a8987; font-size: 12px; }
  .appointment-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 16px; }
  .appointment-actions .btn { margin: 0; }
  .cancel-button { background: #a64c3c; }
  .cancel-button:hover { background: #873d31; }
  .action-message { color: #984b3c; font-size: 13px; }
  .state-card { padding: 32px 20px; border: 1px dashed #cbd9d6; border-radius: 12px; color: #657673; text-align: center; }
  .state-card strong { display: block; margin-bottom: 6px; color: #294441; font-size: 16px; }
  .state-card.error { border-color: #efc8c0; background: #fff8f6; color: #984b3c; }
  .state-card.error strong { color: #984b3c; }
  .browse-link { margin-top: 14px; }
  @media (max-width: 720px) {
    main { margin-top: 26px; }
    .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .patient-tag { display: none; }
  }
  @media (max-width: 480px) {
    header { padding: 14px 16px; gap: 10px 14px; }
    header .brand { width: 100%; }
    main { padding: 0 12px; }
    .stats { gap: 9px; }
    .stat { min-height: 86px; padding: 14px; }
    .stat-value { font-size: 24px; }
    .appointments-panel { padding: 15px; }
    .panel-heading { align-items: start; flex-direction: column; }
    .appointment-details { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  }
</style>
</head>
<body>
<header>
  <a class="brand" href="<%= request.getContextPath() %>/html/index.jsp">MediBook-7</a>
  <a href="<%= request.getContextPath() %>/doctors">Doctors</a>
  <a href="<%= request.getContextPath() %>/myappointments" aria-current="page">My appointments</a>
  <span class="nav-spacer"></span>
  <a href="<%= request.getContextPath() %>/Logout">Log out</a>
</header>
<main>
<div class="page-heading">
  <div>
    <p class="eyebrow">Your care, all in one place</p>
    <h1>My appointments</h1>
    <p class="subtitle">Review your appointment history and current status.</p>
  </div>
  <span class="patient-tag">Patient #<%= request.getAttribute("patientId") %></span>
</div>

<section class="stats" aria-label="Appointment summary">
  <div class="stat"><span class="stat-label">Total appointments</span><strong class="stat-value" id="total-count">0</strong></div>
  <div class="stat"><span class="stat-label">Confirmed</span><strong class="stat-value" id="confirmed-count">0</strong></div>
  <div class="stat"><span class="stat-label">Completed</span><strong class="stat-value" id="completed-count">0</strong></div>
  <div class="stat"><span class="stat-label">Cancelled</span><strong class="stat-value" id="cancelled-count">0</strong></div>
</section>

<section class="appointments-panel" aria-labelledby="appointments-title">
  <div class="panel-heading">
    <h2 id="appointments-title">Appointment history</h2>
    <p class="panel-note">Your most recent appointments appear first.</p>
  </div>
  <div id="appointments-list" class="appointment-list" aria-live="polite"></div>
</section>

<textarea id="appointments-data" hidden aria-hidden="true" style="display: none"><%= appointmentsJson
        .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
<textarea id="appointments-error" hidden aria-hidden="true" style="display: none"><%= appointmentsError
        .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") %></textarea>
</main>
<script>
  const appointmentList = document.getElementById("appointments-list");
  const appointmentData = document.getElementById("appointments-data").value;
  const loadError = document.getElementById("appointments-error").value;

  function showState(title, message, isError) {
    const state = document.createElement("div");
    state.className = "state-card" + (isError ? " error" : "");
    const heading = document.createElement("strong");
    heading.textContent = title;
    const description = document.createElement("span");
    description.textContent = message;
    state.append(heading, description);
    if (!isError) {
      const link = document.createElement("a");
      link.className = "btn browse-link";
      link.href = "<%= request.getContextPath() %>/doctors";
      link.textContent = "Browse doctors";
      state.appendChild(link);
    }
    appointmentList.replaceChildren(state);
  }

  function formatTimestamp(value) {
    if (!value) return "-";
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? value
      : new Intl.DateTimeFormat(undefined, {
          dateStyle: "medium",
          timeStyle: "short"
        }).format(date);
  }

  function addDetail(container, label, value, extraClass) {
    const detail = document.createElement("div");
    if (extraClass) detail.className = extraClass;
    const labelElement = document.createElement("span");
    labelElement.className = "detail-label";
    labelElement.textContent = label;
    const valueElement = document.createElement("span");
    valueElement.className = "detail-value";
    valueElement.textContent = value == null || value === "" ? "-" : String(value);
    detail.append(labelElement, valueElement);
    container.appendChild(detail);
  }

  function renderAppointment(appointment) {
    const card = document.createElement("article");
    card.className = "appointment-card";

    const top = document.createElement("div");
    top.className = "appointment-top";
    const heading = document.createElement("h3");
    heading.className = "appointment-number";
    heading.textContent = "Appointment #" + appointment.appointment_id;
    const status = String(appointment.status || "UNKNOWN").toUpperCase();
    const badge = document.createElement("span");
    badge.className = "status status-" + (
      ["CONFIRMED", "COMPLETED", "CANCELLED"].includes(status)
        ? status.toLowerCase()
        : "other"
    );
    badge.textContent = status;
    top.append(heading, badge);

    const details = document.createElement("div");
    details.className = "appointment-details";
    addDetail(details, "Doctor", "Doctor #" + (appointment.doctor_id ?? "-"));
    addDetail(details, "Time slot", "Slot #" + (appointment.slot_id ?? "-"));
    addDetail(details, "Reason for visit", appointment.reason, "reason-detail");

    const timestamps = document.createElement("div");
    timestamps.className = "timestamps";
    const created = document.createElement("span");
    created.textContent = "Booked: " + formatTimestamp(appointment.created_at);
    const updated = document.createElement("span");
    updated.textContent = "Last updated: " + formatTimestamp(appointment.updated_at);
    timestamps.append(created, updated);

    card.append(top, details, timestamps);
    if (status === "CONFIRMED") {
      const actions = document.createElement("div");
      actions.className = "appointment-actions";

      const rescheduleLink = document.createElement("a");
      rescheduleLink.className = "btn";
      rescheduleLink.textContent = "Reschedule";
      const rescheduleQuery = new URLSearchParams({
        doctor_id: String(appointment.doctor_id),
        reschedule_appointment_id: String(appointment.appointment_id),
        reason: String(appointment.reason || "")
      });
      rescheduleLink.href = "<%= request.getContextPath() %>/slots?" + rescheduleQuery;

      const cancelButton = document.createElement("button");
      cancelButton.type = "button";
      cancelButton.className = "btn cancel-button";
      cancelButton.textContent = "Cancel";

      const actionMessage = document.createElement("span");
      actionMessage.className = "action-message";
      actionMessage.setAttribute("role", "status");

      cancelButton.addEventListener("click", async function () {
        if (!window.confirm("Cancel appointment #" + appointment.appointment_id + "?")) {
          return;
        }
        cancelButton.disabled = true;
        actionMessage.textContent = "Canceling appointment...";
        try {
          const response = await fetch("<%= request.getContextPath() %>/myappointments", {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: new URLSearchParams({
              appointment_id: String(appointment.appointment_id)
            })
          });
          const responseText = await response.text();
          let result = {};
          try {
            result = responseText ? JSON.parse(responseText) : {};
          } catch (error) {
            throw new Error("Unexpected response from the appointment service.");
          }
          if (!response.ok) {
            throw new Error(result.error && result.error.message
              ? result.error.message
              : "Could not cancel this appointment.");
          }
          window.location.reload();
        } catch (error) {
          actionMessage.textContent = error.message || "Could not cancel this appointment.";
          cancelButton.disabled = false;
        }
      });

      actions.append(rescheduleLink, cancelButton, actionMessage);
      card.appendChild(actions);
    }
    return card;
  }

  if (loadError) {
    showState("Appointments unavailable", loadError, true);
  } else {
    try {
      const appointments = JSON.parse(appointmentData);
      if (!Array.isArray(appointments)) {
        throw new Error("Expected an appointment list.");
      }

      const counts = { CONFIRMED: 0, COMPLETED: 0, CANCELLED: 0 };
      appointments.forEach(function (appointment) {
        const status = String(appointment.status || "").toUpperCase();
        if (Object.prototype.hasOwnProperty.call(counts, status)) {
          counts[status] += 1;
        }
      });

      document.getElementById("total-count").textContent = appointments.length;
      document.getElementById("confirmed-count").textContent = counts.CONFIRMED;
      document.getElementById("completed-count").textContent = counts.COMPLETED;
      document.getElementById("cancelled-count").textContent = counts.CANCELLED;

      if (appointments.length === 0) {
        showState("No appointments yet", "Your booked appointments will show up here.", false);
      } else {
        appointmentList.replaceChildren(...appointments.map(renderAppointment));
      }
    } catch (error) {
      showState("Could not display appointments", "The appointment service returned an invalid response.", true);
    }
  }
</script>
</body>
</html>
