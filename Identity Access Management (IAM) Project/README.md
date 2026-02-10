# IAM Project — Keycloak PoC

Overview
- Dockerized Keycloak backed by Postgres
- Realm: `Infotact` with realm roles `Admin`, `Developer`, `Viewer`
- Sample OIDC client `flask-app` and a minimal Flask application performing OIDC code flow
- Proposed core user DB schema in `sql/user_schema.sql`

Quick start (development/demo)

1. Start Keycloak + Postgres

```powershell
cd "C:\Users\Dell\Desktop\Identity Access Management (IAM) Project"
docker compose up -d
```

Keycloak will be available at `http://localhost:8080/auth`. Initial admin user is `admin` / `ChangeMeAdmin!123` (change immediately for production).

2. Run the Flask demo app

```powershell
cd "C:\Users\Dell\Desktop\Identity Access Management (IAM) Project\flask-app"
python -m pip install -r requirements.txt
$env:FLASK_APP = 'app.py'
$env:FLASK_ENV = 'development'
python -m flask run
```

3. Gate checks & next steps
- Visit `http://localhost:5000` and click "Login with Keycloak". You should be redirected to the Keycloak login page and back after successful auth.
- Verify the access token `access_token` in the Flask callback output — decode it to confirm `realm_access` and group claims.

Security & Hardening notes (action items)
- Replace the demo admin password and avoid exposing Keycloak admin console publicly; route through an authenticated admin network or reverse proxy.
- Enable TLS (HTTPS) in front of Keycloak (eg. via ingress/nginx or a load balancer).
- For production, run Keycloak in clustered mode and use an external, managed Postgres instance.
- Configure event logging and MFA flows (next steps in weeks 3–4).
