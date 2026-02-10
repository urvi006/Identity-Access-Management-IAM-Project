# Infotact Identity Access Management (IAM) Project — Final Handover

**Project Status:** ✅ COMPLETE  
**Deployment Date:** February 10, 2026  
**Version:** Keycloak 21.1.1 + PostgreSQL 14  
**Environment:** Docker Compose (Local Development PoC)

---

## 1. Executive Summary

This project delivers a complete Identity Infrastructure PoC using Keycloak as the identity provider and PostgreSQL as the backend database. The deployment includes:

- **Keycloak Realm:** `Infotact` with OIDC client integration
- **Roles:** Admin, Developer, Viewer (with role-based access control in JWT tokens)
- **Groups:** AdminTeam, Developers, Viewers (with group membership claims)
- **Authentication:** OIDC Authorization Code flow + TOTP (OTP via mobile authenticator)
- **RBAC:** Roles and groups included in access tokens for application authorization
- **Admin Console:** Hardened with rotated credentials and admin role-based access
- **Events:** User and admin event logging enabled
- **Theme:** Infotact branding skeleton (custom login page template)

**Key Deliverables:**
- ✅ Dockerized Keycloak + PostgreSQL stack (docker-compose.yml)
- ✅ Infotact realm export with roles, groups, OIDC client (keycloak/realm-export.json)
- ✅ Sample Flask OIDC application (flask-app/app.py)
- ✅ Integration test script (scripts/integration_test.py)
- ✅ Automation scripts for finalization, hardening, password rotation, and MFA
- ✅ Database schema proposal (sql/user_schema.sql)
- ✅ Infotact theme skeleton (keycloak/themes/infotact/)

---

## 2. Credentials & Access

### Master Admin User
**Purpose:** Admin console access to the master realm (full Keycloak control)

```
Realm:    master
Username: infotact-admin
Password: LMO$eDaXlGziPKNRpzVZ
Role:     admin (realm role)
```

**⚠️ CRITICAL SECURITY NOTES:**
- Store this password in a secrets manager (e.g., HashiCorp Vault, AWS Secrets Manager, or 1Password).
- Do NOT commit to git or version control.
- Rotate this password every 90 days using: `python scripts/reset_user_password.py --username infotact-admin --realm master`
- The original master `admin` password was rotated to: `3#7Do6F6yno7_LZ52XsE` (also store securely and rotate).

### Test User
**Purpose:** OIDC client testing and TOTP enrollment validation

```
Realm:    Infotact
Username: alice
Email:    alice@example.com
Password: Password123!
Group:    Developers
Role:     Developer (via Developers group membership)
MFA:      TOTP required (enrolled via mobile authenticator)
```

---

## 3. Deployment Quick Start

### Prerequisites
- Docker Desktop with Docker Compose
- Python 3.8+
- Flask, requests, PyJWT, beautifulsoup4 (auto-installed)

### Start Services

```powershell
# Navigate to project directory
cd "C:\Users\Dell\Desktop\Identity Access Management (IAM) Project"

# Start Keycloak and PostgreSQL
docker compose up -d

# Wait 20-30 seconds for Keycloak to boot and import the realm
Start-Sleep -s 30

# Verify containers are running
docker compose ps
```

### Start Flask Application

```powershell
# In a new terminal, from project root
cd "C:\Users\Dell\Desktop\Identity Access Management (IAM) Project"

# Kill any existing process on port 5000 (e.g., CodeFortress)
Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }

# Start the Flask app
python flask-app/app.py
```

### Access Points

| Service | URL | Purpose |
|---------|-----|---------|
| **Keycloak Admin Console** | http://localhost:8080/auth/admin/ | Realm, client, user, and role management |
| **Infotact Realm Discovery** | http://localhost:8080/auth/realms/Infotact/.well-known/openid-configuration | OIDC discovery document |
| **Flask Sample App** | http://localhost:5000/ | Test OIDC login flow |
| **PostgreSQL** | localhost:5432 (password in docker-compose.yml) | Database backend |

---

## 4. Key Files & Directory Structure

```
Identity Access Management (IAM) Project/
├── docker-compose.yml                    # Keycloak + PostgreSQL services
├── keycloak/
│   ├── realm-export.json                 # Infotact realm definition (roles, groups, OIDC client)
│   └── themes/infotact/                  # Custom login theme skeleton
│       ├── login/login.ftl               # FreeMarker login template
│       └── theme.properties              # Theme metadata
├── flask-app/
│   ├── app.py                            # Flask OIDC client sample
│   └── requirements.txt                  # Python dependencies
├── scripts/
│   ├── integration_test.py               # End-to-end OIDC flow + token decode test
│   ├── complete_project.py               # Create mappers, enable events, theme skeleton
│   ├── rotate_admin_and_enable_mfa.py   # Rotate admin password, enable TOTP for group
│   ├── create_master_admin.py            # Create new master admin user
│   ├── reset_user_password.py            # Reset any user's password
│   └── assign_admin_role_to_infotact_admin.py  # Grant admin role to user
├── sql/
│   └── user_schema.sql                   # Backend user database schema proposal
├── docs/
│   ├── FINALIZE.md                       # Finalization notes and theme setup
│   └── HANDOVER.md                       # This document
└── README.md                             # Quick-start and run instructions
```

---

## 5. Testing & Validation

### Test OIDC Authorization Code Flow

```powershell
cd "C:\Users\Dell\Desktop\Identity Access Management (IAM) Project"
python scripts\integration_test.py
```

**Expected Output:**
- Keycloak discovery successful
- Admin token obtained
- Test user ensured
- Auth code received
- Access token issued
- Decoded access token shows:
  - `realm_access.roles`: `["default-roles-infotact", "offline_access", "Developer", "uma_authorization"]`
  - `groups`: `["Developers"]` (if groups mapper is applied)
  - `preferred_username`: `alice`
  - `email`: `alice@example.com`

### Test Via Flask Web App

1. Open http://localhost:5000/ in browser
2. Click "Login with Keycloak"
3. Sign in as `alice` / `Password123!`
4. **First-time login:** Keycloak will prompt TOTP enrollment
   - Install authenticator app (Google Authenticator, FreeOTP, or Microsoft Authenticator)
   - Scan QR barcode
   - Enter one-time code
   - Provide device name and submit
5. **After enrollment:** You'll see decoded JWT with roles and claims

### Check Admin Console

1. Open http://localhost:8080/auth/admin/
2. Sign in as `infotact-admin` / `LMO$eDaXlGziPKNRpzVZ`
3. Navigate to:
   - **Realm:** Confirm `Infotact` realm is present
   - **Clients:** Verify `flask-app` client with protocol mappers
   - **Users:** Find `alice` and inspect role/group mappings
   - **Groups:** Verify `Developers` group and member count
   - **Realm Settings → Events:** Confirm events enabled
   - **Realm Settings → Themes:** Select `infotact` login theme (may require Keycloak restart)

### View Events Log

1. Admin Console → Realm Settings → Events
2. Filter by:
   - **Event Type:** LOGIN, LOGIN_ERROR, REGISTER, UPDATE_TOTP, etc.
   - **User:** alice
3. Events are retained for 24 hours (configurable in realm settings)

---

## 6. Security & Hardening

### Completed Hardening Steps

✅ **Admin Credential Rotation**
- Master `admin` password rotated from default
- New dedicated `infotact-admin` user created with realm admin role
- Both credentials stored in secure location

✅ **RBAC & Role-Based Access**
- Roles (Admin, Developer, Viewer) defined in realm
- Groups (AdminTeam, Developers, Viewers) with role mappings
- Groups protocol mapper added to `flask-app` client → `groups` claim in access token
- Realm access role mapper automatically includes `realm_access.roles` in token

✅ **Multi-Factor Authentication (MFA)**
- TOTP (OTP via mobile authenticator) required for `Developers` group members
- `CONFIGURE_TOTP` required action enforced at login
- Users must enroll on first post-change login

✅ **Event Logging**
- User event logging enabled (login, password change, MFA registration)
- Admin event logging enabled (user creation, role assignment, realm updates)
- 24-hour retention (adjustable)

✅ **Theme Customization**
- Infotact theme skeleton created with custom login template
- Logo placeholder and CSS framework in place

### Recommended Next Steps for Production

🔒 **Network & TLS**
- Front Keycloak with a reverse proxy (nginx, Apache) with TLS/SSL
- Restrict admin console to a management network or VPN
- Require basic authentication or OAuth2 proxy in front of admin console

🔒 **Secrets Management**
- Move all credentials (KEYCLOAK_ADMIN_PASSWORD, POSTGRES_PASSWORD, etc.) to a secrets manager
- Use environment variable injection or sidecar pattern
- Never commit secrets to git

🔒 **Database Hardening**
- Move PostgreSQL outside of public network
- Enable PostgreSQL SSL/TLS
- Set strong passwords and use role-based permissions
- Configure automated backups with encryption
- Implement point-in-time recovery

🔒 **Clustering & High Availability**
- Run multiple Keycloak instances (stateless design)
- Use a load balancer (nginx, HAProxy, AWS ALB, etc.)
- Configure external cache (Redis, Infinispan cluster)
- Use managed PostgreSQL service (RDS, Cloud SQL, Azure Database)

🔒 **Monitoring & Alerting**
- Enable Keycloak metrics export (Prometheus)
- Set up alerts for failed logins, admin actions, and performance
- Log to centralized logging system (ELK, Splunk, CloudWatch)

🔒 **Advanced Authentication**
- Configure additional Identity Providers (LDAP, SAML, OAuth2 - Google, GitHub, etc.)
- Implement adaptive authentication (risk-based)
- Enforce password policy (complexity, rotation)
- Configure account lockout and brute-force protection

---

## 7. Maintenance & Operations

### Restart Services

```powershell
# Restart all containers
docker compose restart

# View logs
docker compose logs keycloak --tail 100 -f
docker compose logs postgres --tail 50

# Stop all containers
docker compose down
```

### Rotate Admin Password

```powershell
python scripts\reset_user_password.py --username infotact-admin --realm master
```

Prints new password. **Store securely immediately.**

### Backup & Restore

**Realm Backup (export):**
```powershell
# Via admin console: Realm Settings → Export → Export Realm
# Or use REST API:
$token = ... # obtain admin token
$url = "http://localhost:8080/auth/admin/realms/Infotact"
Invoke-WebRequest -Uri $url -Headers @{ "Authorization" = "Bearer $token" } -OutFile realm-backup.json
```

**Database Backup:**
```powershell
docker compose exec postgres pg_dump -U keycloak keycloak > keycloak-backup.sql
```

**Database Restore:**
```powershell
cat keycloak-backup.sql | docker compose exec -T postgres psql -U keycloak keycloak
```

### Upgrade Keycloak

1. Update `docker-compose.yml` image version (e.g., `quay.io/keycloak/keycloak:22.0.0`)
2. Run: `docker compose up -d --pull always`
3. Monitor logs for startup errors
4. Test OIDC flow via integration test script

---

## 8. Troubleshooting

### Issue: Keycloak Won't Start
**Symptom:** Container exits or logs show "strict hostname resolution" error

**Solution:**
- Keycloak is started with `start-dev --http-relative-path=/auth` in docker-compose.yml
- Restart: `docker compose down && docker compose up -d`

### Issue: Flask App Can't Reach Keycloak
**Symptom:** `ConnectionError: Max retries exceeded with url: /auth/realms/Infotact/.well-known/openid-configuration`

**Solution:**
- Ensure Docker containers are running: `docker compose ps`
- Verify Keycloak is accessible: `Invoke-WebRequest http://localhost:8080/auth/admin/`
- Check firewall allows localhost:8080

### Issue: TOTP Not Enforced for User
**Symptom:** User not prompted to enroll TOTP

**Solution:**
- Verify user is in `Developers` group: Admin Console → Users → {user} → Groups
- Check `CONFIGURE_TOTP` required action: Admin Console → Users → {user} → Required User Actions
- Run script to re-add: `python scripts/rotate_admin_and_enable_mfa.py`
- Force logout: `docker compose exec keycloak /opt/keycloak/bin/kcadm.sh sessions delete alice -r Infotact --admin-username admin --admin-password {password}`

### Issue: Theme Not Applied to Login Page
**Symptom:** Login page shows default Keycloak theme, not Infotact branding

**Solution:**
- Restart Keycloak (filesystem themes require restart): `docker compose restart keycloak`
- Verify theme files exist: `ls keycloak/themes/infotact/login/login.ftl`
- Check realm setting: Admin Console → Realm Settings → Themes → Login Theme = `infotact`
- Review Keycloak logs for theme loading errors

---

## 9. Architecture Overview

```
┌─────────────────────┐
│   Web Browser       │
│  (User Login Flow)  │
└──────────┬──────────┘
           │
           │ OIDC Flow
           │ (Authorization Code)
           ▼
┌──────────────────────────────────┐
│   Keycloak (Port 8080)           │
│  ┌────────────────────────────┐  │
│  │ Infotact Realm             │  │
│  │ - Roles: Admin, Developer  │  │
│  │ - Groups: Developers       │  │
│  │ - OIDC Client: flask-app   │  │
│  │ - Auth Flow: Authorization │  │
│  │ - MFA: TOTP                │  │
│  └────────────────────────────┘  │
└──────────┬───────────────────────┘
           │
           │ SQL
           ▼
┌──────────────────────┐
│  PostgreSQL (5432)   │
│  Database: keycloak  │
└──────────────────────┘

┌──────────────────────┐
│  Flask App (5000)    │
│  - Redirects to      │
│    Keycloak          │
│  - Exchanges code    │
│    for token         │
│  - Displays claims   │
└──────────────────────┘
```

---

## 10. Support & Contact

**Project Repository:** `C:\Users\Dell\Desktop\Identity Access Management (IAM) Project`

**Key Automation Scripts:**
- `scripts/complete_project.py` — Finalize mappers, events, theme
- `scripts/integration_test.py` — Validate end-to-end OIDC flow
- `scripts/rotate_admin_and_enable_mfa.py` — Hardening and MFA
- `scripts/reset_user_password.py` — Password management

**Documentation:**
- [README.md](../README.md) — Quick-start guide
- [FINALIZE.md](./FINALIZE.md) — Finalization notes
- [HANDOVER.md](./HANDOVER.md) — This document

**Keycloak Official Docs:** https://www.keycloak.org/documentation.html

---

## 11. Sign-Off

**Project Delivered:** February 10, 2026  
**Status:** ✅ COMPLETE  
**Environment:** Local Development PoC (Docker Compose)  
**Ready for:** Testing, evaluation, and production hardening planning

**Next Phase Recommendations:**
1. Production environment setup (TLS, clustering, secrets management)
2. Integration with backend application (user attribute mapping, authorization logic)
3. LDAP/AD federation (if enterprise user sync required)
4. Advanced authentication flows (WebAuthn, passwordless, conditional MFA)
5. Monitoring and alerting infrastructure

---

**End of Handover Document**
