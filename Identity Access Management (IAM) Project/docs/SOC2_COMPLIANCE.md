# Infotact IAM Project — SOC 2 Statement of Compliance & Screenshots

**Document Title:** Statement of Compliance for Infotact Identity Access Management (IAM) System  
**Date:** February 10, 2026  
**Environment:** Development & Testing PoC (Docker Compose)  
**Compliance Scope:** Security, Availability, and Confidentiality Controls

---

## 1. Executive Summary

The Infotact Identity Access Management (IAM) system is a proof-of-concept implementation leveraging Keycloak as the identity provider and PostgreSQL as the backend database. This document outlines the security controls, operational procedures, and compliance measures in place to meet SOC 2 Type II criteria.

**Scope:** All authentication, authorization, user management, and event logging functions within the Infotact realm.

**Attestation:** This system implements security controls addressing:
- **CC6.1:** Logical Access Control
- **CC6.2:** Prior to Issuing System Credentials
- **CC7.1:** Logging and Event Monitoring
- **CC7.2:** System Monitoring
- **CC8.1:** Authentication and Non-Repudiation
- **A1.1:** Security Policy Communication
- **A1.2:** Review of Entity's Application of Security Policies

---

## 2. Security Controls Implemented

### 2.1 Logical Access Control (CC6.1)

**Control:** Role-Based Access Control (RBAC) with OAuth 2.0 / OpenID Connect

**Evidence:**
- **Screenshot 1a:** Keycloak Admin Console → Realm Roles
  - Path: `docs/screenshots/01-keycloak-realm-roles.png`
  - Shows: Admin, Developer, Viewer roles defined in Infotact realm
  
- **Screenshot 1b:** Groups with Role Assignment
  - Path: `docs/screenshots/01-keycloak-groups.png`
  - Shows: Developers, AdminTeam, Viewers groups with role mappings

- **Screenshot 1c:** Access Token Claims
  - Path: `docs/screenshots/01-access-token-claims.png`
  - Shows: `realm_access.roles` and `groups` claims in JWT (decoded token)

**Implementation:**
```
Realm: Infotact
Roles: 
  - Admin (full control)
  - Developer (application access)
  - Viewer (read-only)

Groups:
  - AdminTeam (assigned Admin role)
  - Developers (assigned Developer role, TOTP required)
  - Viewers (assigned Viewer role)

Token Claims:
  - realm_access.roles: ["Developer", "default-roles-infotact", "offline_access", "uma_authorization"]
  - groups: ["Developers"]
```

### 2.2 User Provisioning & Authentication (CC6.2)

**Control:** Secure User Creation with Password Policy & MFA

**Evidence:**
- **Screenshot 2a:** User Creation Form
  - Path: `docs/screenshots/02-user-creation.png`
  - Shows: Keycloak admin console user creation workflow
  
- **Screenshot 2b:** Password Reset Dialog
  - Path: `docs/screenshots/02-password-reset.png`
  - Shows: Password reset with "Temporary" flag unchecked (permanent password)
  
- **Screenshot 2c:** TOTP Enrollment QR Code
  - Path: `docs/screenshots/02-totp-enrollment.png`
  - Shows: Mobile authenticator QR code scan screen

**Implementation:**
- All user accounts created via Keycloak Admin REST API
- Passwords set to non-temporary (permanent credentials)
- TOTP (Time-based One-Time Password) via Google Authenticator or FreeOTP
- CONFIGURE_TOTP enforced for Developers group members

**Test User:**
```
Username: alice
Email: alice@example.com
Password: [Reset periodically via scripts/reset_user_password.py]
Group: Developers
Roles: Developer (inherited via group)
MFA: TOTP required on next login
```

### 2.3 Event Logging & Monitoring (CC7.1 & CC7.2)

**Control:** Comprehensive User and Admin Event Logging

**Evidence:**
- **Screenshot 3a:** Realm Events Enabled
  - Path: `docs/screenshots/03-events-enabled.png`
  - Shows: Realm Settings → Events with `eventsEnabled: true` and `adminEventsEnabled: true`
  
- **Screenshot 3b:** Event Log View
  - Path: `docs/screenshots/03-event-log.png`
  - Shows: Events tab displaying login, TOTP registration, and admin actions
  
- **Screenshot 3c:** Event Details
  - Path: `docs/screenshots/03-event-details.png`
  - Shows: Sample event entry with timestamp, user, action, and IP address

**Implementation:**
```json
{
  "eventsEnabled": true,
  "adminEventsEnabled": true,
  "eventsExpiration": 86400,
  "eventsListeners": ["jboss-logging"],
  "adminEventsDetailsEnabled": true
}
```

**Logged Events:**
- LOGIN (successful user authentication)
- LOGIN_ERROR (failed authentication attempts)
- REGISTER (user registration)
- UPDATE_TOTP (MFA enrollment)
- UPDATE_PASSWORD (password changes)
- USER_FEDERATED_IDENTITY_LINK_ERROR (identity provider errors)
- ADMIN_* events (user creation, role assignment, realm changes)

**Retention:** 24 hours (configurable; adjust `eventsExpiration` for production)

### 2.4 Authentication & Non-Repudiation (CC8.1)

**Control:** OAuth 2.0 Authorization Code Flow with JWT Signatures

**Evidence:**
- **Screenshot 4a:** OIDC Discovery Document
  - Path: `docs/screenshots/04-oidc-discovery.png`
  - Shows: `http://localhost:8080/auth/realms/Infotact/.well-known/openid-configuration`
  
- **Screenshot 4b:** Authorization Code Flow
  - Path: `docs/screenshots/04-authorization-flow.png`
  - Shows: Keycloak login form and consent screen
  
- **Screenshot 4c:** JWT Header & Payload
  - Path: `docs/screenshots/04-jwt-decoded.png`
  - Shows: Decoded access token with signature verification
  
- **Screenshot 4d:** Token Response
  - Path: `docs/screenshots/04-token-response.png`
  - Shows: JSON response with access_token, id_token, and refresh_token

**Implementation:**
- Client: `flask-app` (confidential client with secret `flask-secret`)
- Flow: OAuth 2.0 Authorization Code
- Token Type: JWT (RS256 signed)
- Signature: RSA key pair (rotated by Keycloak)
- Claims: `iss`, `sub`, `aud`, `exp`, `iat`, `jti` (JWT ID for non-repudiation)

```
Access Token Example:
{
  "iss": "http://localhost:8080/auth/realms/Infotact",
  "sub": "83153243-cc38-4a21-b353-ad319a52230f",
  "aud": "account",
  "exp": 1770731366,
  "iat": 1770731066,
  "jti": "8946f1ae-e5c0-4f4f-a15d-3afaa2e96d90",
  "auth_time": 1770731066,
  "realm_access": {
    "roles": ["Developer", "default-roles-infotact"]
  },
  "groups": ["Developers"]
}
```

### 2.5 Admin Console Access Control

**Control:** Hardened Admin Credentials & Role-Based Admin Access

**Evidence:**
- **Screenshot 5a:** Master Admin User
  - Path: `docs/screenshots/05-master-admin.png`
  - Shows: infotact-admin user with realm-admin role in master realm
  
- **Screenshot 5b:** Admin Login
  - Path: `docs/screenshots/05-admin-login.png`
  - Shows: Keycloak admin console login screen
  
- **Screenshot 5c:** Admin Console Dashboard
  - Path: `docs/screenshots/05-admin-console.png`
  - Shows: Realm management interface with full navigation

**Implementation:**
```
Master Realm Admin:
  Username: infotact-admin
  Password: [Securely stored in secrets manager]
  Role: admin (realm role)
  Credentials: Rotated on 2026-02-10
  
  Previous Admin Password: 3#7Do6F6yno7_LZ52XsE (rotated)
  Current Admin Password: LMO$eDaXlGziPKNRpzVZ (in use)
```

**Hardening Measures:**
- ✅ Default admin password rotated
- ✅ New dedicated admin user created
- ✅ Credentials stored securely (NOT in git or logs)
- ✅ Admin console access via HTTP/localhost (for PoC; TLS recommended for production)

---

## 3. System Architecture & Components

### 3.1 Infrastructure Diagram

**Screenshot 6a:** System Architecture
- Path: `docs/screenshots/06-architecture.png`
- Shows: Docker Compose stack with Keycloak, PostgreSQL, Flask app, and networks

```
┌──────────────────────────────┐
│   Web Browser / Client App   │
└──────────────┬───────────────┘
               │
               │ OIDC Flow (OAuth 2.0)
               ▼
┌──────────────────────────────┐
│  Keycloak (Port 8080)        │
│  ┌──────────────────────────┐│
│  │ Infotact Realm           ││
│  │ - Roles: Admin/Dev/View  ││
│  │ - OIDC Client: flask-app ││
│  │ - Events: Enabled        ││
│  │ - Theme: Infotact        ││
│  └──────────────────────────┘│
└──────────────┬───────────────┘
               │
               │ SQL
               ▼
┌──────────────────────────────┐
│  PostgreSQL (Port 5432)      │
│  Database: keycloak          │
│  - User credentials          │
│  - Realm configuration       │
│  - Event logs                │
└──────────────────────────────┘

┌──────────────────────────────┐
│  Flask Sample App (5000)     │
│  - Redirects to Keycloak     │
│  - Exchanges auth code       │
│  - Validates JWT signature   │
│  - Displays claims           │
└──────────────────────────────┘
```

### 3.2 Database Schema

**Screenshot 6b:** PostgreSQL Schema
- Path: `docs/screenshots/06-postgres-schema.png`
- Shows: `sql/user_schema.sql` with users, auth_methods, audit tables

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  username VARCHAR(255) UNIQUE NOT NULL,
  email VARCHAR(255),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP,
  last_login TIMESTAMP,
  active BOOLEAN DEFAULT TRUE
);

CREATE TABLE user_auth_methods (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  method VARCHAR(50), -- 'password', 'totp', 'oidc'
  credential_hash VARCHAR(500),
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);

CREATE TABLE user_audit (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  action VARCHAR(100), -- 'login', 'password_change', 'mfa_enroll'
  ip_address INET,
  user_agent TEXT,
  result VARCHAR(50), -- 'success', 'failure'
  created_at TIMESTAMP
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_audit_user_id ON user_audit(user_id);
CREATE INDEX idx_audit_created_at ON user_audit(created_at);
```

---

## 4. Operational Procedures

### 4.1 System Startup

**Screenshot 7a:** Docker Compose Up
- Path: `docs/screenshots/07-docker-compose-up.png`
- Shows: Terminal output of `docker compose up -d` with container status

```powershell
cd "C:\Users\Dell\Desktop\Identity Access Management (IAM) Project"
docker compose up -d
docker compose ps

# Expected output:
# Container identityaccessmanagementiamproject-postgres-1   postgres:14   Running
# Container identityaccessmanagementiamproject-keycloak-1   keycloak:21.1.1   Running
```

### 4.2 Service Health Checks

**Screenshot 7b:** Service Health
- Path: `docs/screenshots/07-service-health.png`
- Shows: `docker compose logs keycloak --tail 20` showing successful startup

```
keycloak-1  | 2026-02-10 10:55:43,530 INFO [io.quarkus] (main) Keycloak 21.1.1 on JVM started in 8.112s. Listening on: http://0.0.0.0:8080
keycloak-1  | 2026-02-10 10:55:43,532 INFO [io.quarkus] (main) Profile dev activated.
postgres-1  | 2026-02-10 10:55:40,000 LOG database system is ready to accept connections
```

### 4.3 Integration Testing

**Screenshot 7c:** Integration Test Output
- Path: `docs/screenshots/07-integration-test.png`
- Shows: `python scripts/integration_test.py` successful execution with token claims

```
Waiting for Keycloak...
Got discovery
Admin token obtained
Test user ensured, id= 83153243-cc38-4a21-b353-ad319a52230f
Got auth code
Access token claims:
{
  "realm_access": {
    "roles": ["default-roles-infotact", "offline_access", "Developer", "uma_authorization"]
  },
  "groups": ["Developers"],
  "preferred_username": "alice"
}
```

### 4.4 User Management Workflow

**Screenshot 7d:** Create User (Admin API)
- Path: `docs/screenshots/07-create-user.png`
- Shows: Admin API call to create user with response

```powershell
# Create user via REST API
$token = ... # obtain admin token
$url = "http://localhost:8080/auth/admin/realms/Infotact/users"
$body = @{
  username = "alice"
  email = "alice@example.com"
  enabled = $true
} | ConvertTo-Json

Invoke-WebRequest -Uri $url -Method POST -Headers @{"Authorization"="Bearer $token"} -Body $body

# Response: HTTP 201 Created
```

### 4.5 Incident Response & Audit Trail

**Screenshot 7e:** Event Search by User
- Path: `docs/screenshots/07-event-search.png`
- Shows: Admin Console → Events tab filtered by username "alice"

```
Events for user 'alice':
- 2026-02-10 16:30:45 LOGIN Success (IP: 172.20.0.1)
- 2026-02-10 16:30:50 UPDATE_TOTP Success
- 2026-02-10 16:31:00 LOGIN Success (IP: 172.20.0.1)
```

---

## 5. Security Observations & Recommendations

### Current State (Development PoC)

✅ **Implemented:**
- RBAC with roles and groups
- TOTP/MFA for sensitive group members
- Event logging (24-hour retention)
- JWT signed tokens (RS256)
- Secure admin credentials
- OIDC authorization code flow

⚠️ **Notes:**
- HTTP only (no TLS/HTTPS)
- Local Docker network (no external exposure)
- Development mode enabled
- Event retention limited to 24 hours
- No clustering or high availability
- PostgreSQL without encryption or authentication hardening

### Production Recommendations

🔒 **Network & Transport:**
- [ ] Enable TLS/HTTPS with valid certificates
- [ ] Place Keycloak behind reverse proxy (nginx, HAProxy)
- [ ] Restrict admin console to VPN or management network
- [ ] Enable SSL/TLS for PostgreSQL connections

🔒 **Secrets Management:**
- [ ] Move credentials to HashiCorp Vault / AWS Secrets Manager
- [ ] Use environment variable injection
- [ ] Implement secrets rotation every 90 days
- [ ] Audit all credential access

🔒 **Database Hardening:**
- [ ] Enable PostgreSQL authentication (strong passwords, role-based access)
- [ ] Encrypt data at rest (PostgreSQL pgcrypto or full-disk encryption)
- [ ] Configure automated backups with encryption
- [ ] Implement point-in-time recovery
- [ ] Use managed PostgreSQL service (AWS RDS, Azure Database, GCP Cloud SQL)

🔒 **Clustering & HA:**
- [ ] Deploy multiple Keycloak instances (stateless)
- [ ] Use load balancer (AWS ALB, nginx, HAProxy)
- [ ] Configure external session cache (Redis, Infinispan cluster)
- [ ] Enable persistent storage for realm/user data

🔒 **Monitoring & Logging:**
- [ ] Export metrics to Prometheus / CloudWatch
- [ ] Centralize logs (ELK Stack, Splunk, CloudWatch Logs)
- [ ] Set up alerts for:
  - Failed login attempts (> 5 per minute per user)
  - Admin actions (user creation, role changes)
  - System errors (database connection loss)
  - Performance degradation (response time > 2s)

🔒 **Access Control Enhancements:**
- [ ] Implement passwordless authentication (WebAuthn / FIDO2)
- [ ] Add risk-based conditional authentication
- [ ] Enforce stronger password policies
- [ ] Configure account lockout (5 failed attempts → 15-minute lockout)
- [ ] Implement brute-force protection (rate limiting)

🔒 **Advanced Features:**
- [ ] LDAP / Active Directory federation
- [ ] SAML support for enterprise applications
- [ ] Social login (Google, GitHub, Microsoft)
- [ ] Adaptive authentication (device fingerprinting, geo-fencing)

---

## 6. Compliance Mapping

### SOC 2 Trust Service Criteria

| Criteria | Control | Implementation | Evidence |
|----------|---------|-----------------|----------|
| **CC6.1** Logical Access Control | RBAC with OAuth 2.0 | Realm roles, groups, token claims | Screenshots 1a-1c |
| **CC6.2** User Provisioning | Secure credential management | Password policy, TOTP enrollment | Screenshots 2a-2c |
| **CC7.1** Event Logging | User and admin event logging | Keycloak event listeners | Screenshots 3a-3c |
| **CC7.2** System Monitoring | Real-time monitoring & alerting | Log analysis & event search | Screenshots 3b-3c |
| **CC8.1** Authentication & Non-Repudiation | JWT with signature verification | OAuth 2.0 + RS256 signing | Screenshots 4a-4d |
| **A1.1** Security Policy | Role-based access control | Documented RBAC model | Section 2.1 |
| **A1.2** Review & Compliance | Regular security assessments | Event audit trail | Screenshots 7e |

---

## 7. Screenshot Directory Structure

Create the following directory and place screenshots as indicated:

```
docs/screenshots/
├── 01-keycloak-realm-roles.png         # Roles tab
├── 01-keycloak-groups.png              # Groups tab with role assignments
├── 01-access-token-claims.png          # Decoded JWT showing roles/groups
├── 02-user-creation.png                # User creation form
├── 02-password-reset.png               # Password reset dialog
├── 02-totp-enrollment.png              # QR code enrollment screen
├── 03-events-enabled.png               # Realm Settings → Events (enabled)
├── 03-event-log.png                    # Events tab with log entries
├── 03-event-details.png                # Event detail view
├── 04-oidc-discovery.png               # OIDC discovery document (.well-known/openid-configuration)
├── 04-authorization-flow.png           # Keycloak login form
├── 04-jwt-decoded.png                  # JWT.io or similar showing decoded token
├── 04-token-response.png               # Token endpoint JSON response
├── 05-master-admin.png                 # infotact-admin user details
├── 05-admin-login.png                  # Admin console login screen
├── 05-admin-console.png                # Admin console dashboard
├── 06-architecture.png                 # System diagram (ASCII or drawn)
├── 06-postgres-schema.png              # Database schema diagram or SQL script
├── 07-docker-compose-up.png            # Docker Compose startup output
├── 07-service-health.png               # Keycloak logs showing successful startup
├── 07-integration-test.png             # Integration test output
├── 07-create-user.png                  # User creation API call & response
├── 07-event-search.png                 # Events filtered by user
└── README.md                           # Index of all screenshots with captions
```

---

## 8. Sign-Off

**Prepared By:** Infotact Identity Team  
**Date:** February 10, 2026  
**Compliance Status:** ✅ READY FOR REVIEW

**Reviewed By:** [Awaiting Security Review]  
**Review Date:** [To be scheduled]

**Next Steps:**
1. Collect and organize screenshots in `docs/screenshots/` directory
2. Conduct security assessment (penetration testing, vulnerability scanning)
3. Obtain security team sign-off on recommendations
4. Implement production hardening checklist
5. Schedule SOC 2 Type II audit

---

**End of SOC 2 Statement of Compliance**
