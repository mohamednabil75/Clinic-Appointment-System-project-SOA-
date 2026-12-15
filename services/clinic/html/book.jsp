<%@ page import="java.time.LocalDate,java.time.LocalTime,java.time.format.DateTimeParseException" %>
<%!
private String escapeHtml(String value) {
    if (value == null) {
        return "";
    }
    return value.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\"", "&quot;")
            .replace("'", "&#39;");
}
%>
<%
String doctorId = request.getParameter("doctor_id");
String slotId = request.getParameter("slot_id");
String date = request.getParameter("date");
String startTime = request.getParameter("start_time");
String rescheduleAppointmentId = request.getParameter("reschedule_appointment_id");
String reason = request.getParameter("reason");
reason = reason == null ? "" : reason;
String selectionError = null;
if (rescheduleAppointmentId != null && !rescheduleAppointmentId.trim().isEmpty()) {
    try {
        int parsedAppointmentId = Integer.parseInt(rescheduleAppointmentId.trim());
        if (parsedAppointmentId <= 0) {
            throw new NumberFormatException();
        }
        rescheduleAppointmentId = Integer.toString(parsedAppointmentId);
    } catch (NumberFormatException e) {
        rescheduleAppointmentId = "";
        selectionError = "Choose a valid appointment to reschedule.";
    }
} else {
    rescheduleAppointmentId = "";
}
try {
    int parsedDoctorId = Integer.parseInt(doctorId == null ? "" : doctorId.trim());
    int parsedSlotId = Integer.parseInt(slotId == null ? "" : slotId.trim());
    if (parsedDoctorId <= 0 || parsedSlotId <= 0) {
        throw new NumberFormatException();
    }
    doctorId = Integer.toString(parsedDoctorId);
    slotId = Integer.toString(parsedSlotId);
    date = LocalDate.parse(date == null ? "" : date.trim()).toString();
    startTime = LocalTime.parse(startTime == null ? "" : startTime.trim()).toString();
} catch (NumberFormatException | DateTimeParseException e) {
    selectionError = "Choose a doctor and available time from the slots page.";
}
String doctorName = escapeHtml(request.getParameter("doctor_name"));
String specialty = escapeHtml(request.getParameter("specialty"));
String room = escapeHtml(request.getParameter("room"));
%>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MediBook-7</title>
<link rel="stylesheet" href="http://localhost:8080/clinic/html/style.css">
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
<h1><%= rescheduleAppointmentId.isEmpty() ? "Book appointment" : "Reschedule appointment" %></h1>
<% if (selectionError != null) { %>
<p class="error"><%= selectionError %></p>
<a class="btn" href="<%= request.getContextPath() %>/slots">Choose an available time</a>
<% } else { %>
<div class="box">
  <p><b>Doctor:</b> <%= doctorName.isEmpty() ? "Doctor " + doctorId : doctorName %>
    <%= specialty.isEmpty() ? "" : "(" + specialty + ")" %></p>
  <% if (!room.isEmpty()) { %>
  <p><b>Room:</b> <%= room %></p>
  <% } %>
  <p><b>Date:</b> <%= date %></p>
  <p><b>Time:</b> <%= startTime %></p>
</div>
<div class="box" aria-live="polite">
  <h2>Price breakdown</h2>
  <p id="quote-status">Calculating price...</p>
  <dl id="quote-breakdown" hidden>
    <dt>Consultation fee</dt><dd id="quote-consultation-fee"></dd>
    <dt>Loyalty discount</dt><dd id="quote-loyalty-discount"></dd>
    <dt>Insurance plan</dt><dd id="quote-insurance-plan"></dd>
    <dt>Insurance covered</dt><dd id="quote-insurance-covered"></dd>
    <dt>Booking fee</dt><dd id="quote-booking-fee"></dd>
    <dt><b>Total</b></dt><dd id="quote-total"><b></b></dd>
  </dl>
</div>
<form class="box" method="post" action="<%= request.getContextPath() %>/book">
  <input type="hidden" name="doctor_id" value="<%= doctorId %>">
  <input type="hidden" name="slot_id" value="<%= slotId %>">
  <input type="hidden" name="reschedule_appointment_id" value="<%= rescheduleAppointmentId %>">
  <label>Reason for visit <textarea name="reason" rows="3" required><%= escapeHtml(reason) %></textarea></label>
  <button id="confirm-booking" type="submit" disabled>Confirm booking</button>
</form>
<% } %>
</main>
<% if (selectionError == null) { %>
<script>
  (async function () {
    const status = document.getElementById("quote-status");
    const breakdown = document.getElementById("quote-breakdown");
    function formatPrice(value) {
      const amount = Number(value);
      if (!Number.isFinite(amount)) {
        throw new Error("The price service returned an invalid amount.");
      }
      return amount.toFixed(2) + " EGP";
    }

    try {
      const quoteUrl = new URL("<%= request.getContextPath() %>/quote", window.location.origin);
      quoteUrl.search = new URLSearchParams({
        doctor_id: "<%= doctorId %>"
      });
      const response = await fetch(quoteUrl.toString(), {
        headers: { "Accept": "application/json" }
      });
      const responseText = await response.text();
      let quote;
      try {
        quote = responseText ? JSON.parse(responseText) : {};
      } catch (error) {
        throw new Error("Unexpected response while calculating the price.");
      }
      if (!response.ok) {
        throw new Error(
          quote && quote.error && quote.error.message
            ? quote.error.message
            : "Unable to calculate the price."
        );
      }

      document.getElementById("quote-consultation-fee").textContent =
        formatPrice(quote.consultation_fee);
      document.getElementById("quote-loyalty-discount").textContent =
        "-" + formatPrice(quote.loyalty_discount);
      document.getElementById("quote-insurance-plan").textContent =
        quote.insurance_plan || "None";
      document.getElementById("quote-insurance-covered").textContent =
        "-" + formatPrice(quote.insurance_covered);
      document.getElementById("quote-booking-fee").textContent =
        formatPrice(quote.booking_fee);
      document.querySelector("#quote-total b").textContent =
        formatPrice(quote.total);
      status.hidden = true;
      breakdown.hidden = false;
      document.getElementById("confirm-booking").disabled = false;
    } catch (error) {
      status.textContent = error.message || "Unable to calculate the price.";
    }
  })();
</script>
<% } %>
</body>
</html>
