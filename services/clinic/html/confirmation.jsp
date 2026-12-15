<%@ page contentType="text/html; charset=UTF-8" %>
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
String bookingResponse = (String) request.getAttribute("bookingResponse");
String bookingError = (String) request.getAttribute("bookingError");
boolean rescheduleCompleted = Boolean.TRUE.equals(
        request.getAttribute("rescheduleCompleted"));
boolean reschedulePartialFailure = Boolean.TRUE.equals(
        request.getAttribute("reschedulePartialFailure"));
%>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MediBook-7</title>
<link rel="stylesheet" href="<%= request.getContextPath() %>/html/style.css">
</head>
<body>
<header>
  <a class="brand" href="<%= request.getContextPath() %>/html/index.jsp">MediBook-7</a>
  <a href="<%= request.getContextPath() %>/doctors">Doctors</a>
  <a href="<%= request.getContextPath() %>/html/myappointments.jsp">My appointments</a>
<% if (session.getAttribute("patient_id") != null) { %>
    <a href="<%= request.getContextPath() %>/Logout">Log out</a>
<% } else { %>
    <a href="<%= request.getContextPath() %>/Login">Log in</a>
<% } %>
</header>
<main>
<h1 id="confirmation-heading"><%= bookingResponse == null ? "Booking not completed" :
        rescheduleCompleted ? "Appointment rescheduled" :
        reschedulePartialFailure ? "Reschedule needs attention" : "Booking confirmed" %></h1>
<p id="booking-error" class="error"<%= bookingError == null || bookingError.isEmpty() ? " hidden" : "" %>><%= escapeHtml(bookingError) %></p>
<div id="confirmation-details" class="box" hidden>
  <p><b>Appointment number:</b> <span id="appointment-id"></span></p>
  <p><b>Status:</b> <span id="appointment-status"></span></p>
  <p><b>Doctor:</b> <span id="doctor-name"></span></p>
  <p><b>Room:</b> <span id="doctor-room"></span></p>
  <p><b>Date:</b> <span id="slot-date"></span></p>
  <p><b>Time:</b> <span id="slot-time"></span></p>
  <p><b>Total to pay:</b> <span id="invoice-total"></span></p>
  <p><b>Insurance covered:</b> <span id="insurance-covered"></span></p>
  <p><b>Booking fee:</b> <span id="booking-fee"></span></p>
  <p id="notification" class="ok"></p>
</div>
<% if (bookingResponse != null) { %>
<div id="booking-payload" data-response="<%= escapeHtml(bookingResponse) %>" hidden></div>
<% } %>
<a class="btn" href="<%= request.getContextPath() %>/html/myappointments.jsp">My appointments</a>
<% if (bookingResponse == null) { %>
<a class="btn" href="<%= request.getContextPath() %>/slots">Choose another time</a>
<% } %>
</main>
<script>
  (function () {
    const payload = document.getElementById("booking-payload");
    const error = document.getElementById("booking-error");
    const heading = document.getElementById("confirmation-heading");
    if (!payload) {
      if (error && error.textContent.trim()) {
        try {
          const errorBody = JSON.parse(error.textContent);
          if (errorBody.error && errorBody.error.message) {
            error.textContent = errorBody.error.message;
          }
        } catch (ignored) {
          // Keep the original API error text when it is not JSON.
        }
      }
      return;
    }

    try {
      const booking = JSON.parse(payload.dataset.response);
      if (!booking || !booking.doctor || !booking.slot || !booking.invoice) {
        throw new Error("The booking service returned an incomplete confirmation.");
      }

      function setText(id, value) {
        if (value === undefined || value === null || value === "") {
          throw new Error("The booking service returned an incomplete confirmation.");
        }
        document.getElementById(id).textContent = String(value);
      }

      function formatPrice(value) {
        const amount = Number(value);
        if (!Number.isFinite(amount)) {
          throw new Error("The booking service returned an invalid price.");
        }
        return amount.toFixed(2) + " EGP";
      }

      setText("appointment-id", booking.appointment_id);
      setText("appointment-status", booking.status);
      setText("doctor-name", booking.doctor.name);
      setText("doctor-room", booking.doctor.room);
      setText("slot-date", booking.slot.slot_date);
      setText("slot-time", booking.slot.start_time);
      setText("invoice-total", formatPrice(booking.invoice.total));
      setText("insurance-covered", formatPrice(booking.invoice.insurance_covered));
      setText("booking-fee", formatPrice(booking.invoice.booking_fee));
      setText("notification", "Notification: " + booking.notification);
      document.getElementById("confirmation-details").hidden = false;
      error.hidden = !error.textContent.trim();
    } catch (exception) {
      heading.textContent = "Booking confirmation unavailable";
      error.textContent = exception.message || "Unable to display the booking confirmation.";
      error.hidden = false;
    }
  })();
</script>
</body>
</html>
