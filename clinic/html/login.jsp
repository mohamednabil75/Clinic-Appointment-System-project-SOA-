
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MediBook-7</title>
<link rel="stylesheet" href="http://localhost:8080/clinic/html/style.css">

<style>
    #message {
        display: none;
        padding: 12px 16px;
        margin-top: 15px;
        border-radius: 8px;
        font-size: 14px;
        font-weight: 500;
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
<h1>Log in</h1>

<form class="box" id="loginForm">

  <label>Email
    <input type="email" name="email" required>
  </label>

  <label>Password
    <input type="password" name="password" required>
  </label>

  <button type="submit">Log in</button>

  <p id="message"></p>

  <p>New here? <a href="Register">Register</a></p>

</form>
</main>

<script>
document.getElementById("loginForm").addEventListener("submit", async function(e) {

    e.preventDefault();

    const formData = new FormData(this);

    const data = {
        email: formData.get("email"),
        password: formData.get("password")
    };

    const message = document.getElementById("message");

    try {
        console.log(data)

        const response = await fetch("Login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        console.log(result);

        if (result.error) {
            message.className = "error";
            message.textContent = result.error.message;
        } else {
            message.className = "success";
            message.textContent = "Login successful!";
            window.location.href = "doctors";

        }

    } catch (error) {

        message.className = "error";
        message.textContent = "Server connection failed!";

    }
    
});
</script>

</body>
</html>
