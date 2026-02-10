<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Infotact - Login</title>
  <style>
    body { font-family: Arial, sans-serif; background:#f7f8fb; }
    .brand { text-align:center; margin-top:40px; }
    .login-box { max-width:420px; margin:30px auto; padding:24px; background:#fff; border-radius:6px; box-shadow:0 2px 8px rgba(0,0,0,0.08);} 
  </style>
</head>
<body>
  <div class="brand">
    <img src="/auth/resources/infotact/img/logo.png" alt="Infotact" style="height:64px;" />
  </div>
  <div class="login-box">
    <h2>Welcome to Infotact</h2>
    <div>${msg('loginWelcome')}</div>
    <div>
      <@loginForm/>
    </div>
  </div>
</body>
</html>
