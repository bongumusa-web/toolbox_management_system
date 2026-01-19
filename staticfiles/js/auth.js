document.getElementById('registerForm').addEventListener('submit', async function(e) {
  e.preventDefault();

  const username = document.getElementById('username').value.trim();
  const email = document.getElementById('email').value.trim();
  const password = document.getElementById('password').value;

  // Basic password validation (you can expand this)
  const passwordRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@#$!%*?&]).{8,}$/;
  if (!passwordRegex.test(password)) {
    document.getElementById('message').textContent = 'Password must be at least 8 characters and include uppercase, lowercase, number, and special character.';
    return;
  }

  try {
    const response = await fetch('/api/register/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, email, password })
    });

    if (response.ok) {
      document.getElementById('message').textContent = 'Registration successful! You can now log in.';
      // Optionally redirect to login page
      setTimeout(() => window.location.href = 'login.html', 2000);
    } else {
      const data = await response.json();
      document.getElementById('message').textContent = data.detail || 'Registration failed.';
    }
  } catch (error) {
    document.getElementById('message').textContent = 'Error connecting to server.';
  }
});
