
<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<!DOCTYPE html>
<html lang="en">
<head>
  <style>
    #message {
        display: none;
        padding: 12px 16px;
        margin-top: 15px;
        border-radius: 8px;
        font-size: 14px;
        font-weight: 500;
        transition: all 0.3s ease;
    }

    #message.error {
        display: block;
        color: #b42318;
        background-color: #fef3f2;
        border: 1px solid #fecdca;
    }

    #message.success {
        display: block;
        color: #067647;
        background-color: #ecfdf3;
        border: 1px solid #abefc6;
    }
</style>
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
<h1>Register</h1>
<form class="box" id="registerForm">
  <label>Full name <input type="text" name="name" required></label>
  <label>Email <input type="email" name="email" required></label>
  <label>Phone (11 digits, starts with 01) <input type="text" name="phone" pattern="01[0-9]{9}" required></label>
  <label>Password (at least 6 characters) <input type="password" name="password" minlength="6" required></label>
  <label>Insurance plan
    <select name="insurance_plan_code">
      <option value="">None</option>
      <option value="BASIC">BASIC</option>
      <option value="GOLD">GOLD</option>
      <option value="STAFF">STAFF</option>
    </select>
  </label>
  <button type="submit">Register</button>
  <p id="message"></p>
  <p>Already have an account? <a href="Login">Log in</a></p>
</form>
</main>

<script>
document.getElementById("registerForm").addEventListener("submit", async function(e) {
    e.preventDefault();

    const formData = new FormData(this);

    const data = {
        name: formData.get("name"),
        email: formData.get("email"),
        phone: formData.get("phone"),
        password: formData.get("password")
    };

    const insurance = formData.get("insurance_plan_code");

    if (insurance && insurance !="None") {
    console.log(data)

        data.insurance_plan_code = insurance;
    }
    console.log(data)
    try {
        const response = await fetch("Register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();
        console.log(result)

        const message = document.getElementById("message");

        if (result.error) {
            message.className = "error";
            message.textContent = result.error.message;
        } else {
            message.className = "success";
            message.textContent = "Registration successful!";
        }

    } catch (error) {
        document.getElementById("message").textContent =
            "Server connection failed!";
    }
});
</script>

</body>
</html>
