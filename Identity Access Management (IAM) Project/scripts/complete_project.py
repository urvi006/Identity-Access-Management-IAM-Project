#!/usr/bin/env python3
"""Complete project automation for Infotact Keycloak realm.

This script performs idempotent finalization steps against a running Keycloak
instance on http://localhost:8080/auth for the realm 'Infotact'. It will:
- create a groups protocol mapper for the `flask-app` client (adds `groups` claim)
- enable basic user/admin event logging for the realm
- create a minimal theme skeleton under `keycloak/themes/infotact/`

Usage: python scripts/complete_project.py

Note: Requires Python `requests`. Run inside the repo where Keycloak is running.
"""
import os
import sys
import json
import requests

KEYCLOAK_BASE = os.environ.get("KEYCLOAK_BASE", "http://localhost:8080/auth")
REALM = os.environ.get("KEYCLOAK_REALM", "Infotact")
ADMIN_USER = os.environ.get("KEYCLOAK_ADMIN", "admin")
ADMIN_PASS = os.environ.get("KEYCLOAK_ADMIN_PASSWORD", "ChangeMeAdmin!123")


def admin_token():
    url = f"{KEYCLOAK_BASE}/realms/master/protocol/openid-connect/token"
    r = requests.post(url, data={
        "grant_type": "password",
        "client_id": "admin-cli",
        "username": ADMIN_USER,
        "password": ADMIN_PASS,
    })
    r.raise_for_status()
    return r.json()["access_token"]


def find_client(admin_token, client_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/clients?clientId={client_id}"
    r = requests.get(url, headers={"Authorization": f"Bearer {admin_token}"})
    r.raise_for_status()
    items = r.json()
    return items[0] if items else None


def ensure_groups_mapper(admin_token, client_id):
    client = find_client(admin_token, client_id)
    if not client:
        print(f"Client '{client_id}' not found in realm {REALM}")
        return
    client_uuid = client["id"]
    # check existing mappers
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/clients/{client_uuid}/protocol-mappers/models"
    r = requests.get(url, headers={"Authorization": f"Bearer {admin_token}"})
    r.raise_for_status()
    existing = r.json()
    for m in existing:
        if m.get("name") == "groups":
            print("Groups mapper already exists on client")
            return

    mapper = {
        "name": "groups",
        "protocol": "openid-connect",
        "protocolMapper": "oidc-group-membership-mapper",
        "consentRequired": False,
        "config": {
            "full.path": "false",
            "access.token.claim": "true",
            "id.token.claim": "false",
            "claim.name": "groups",
            "userinfo.token.claim": "false"
        }
    }
    r = requests.post(url, headers={"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}, data=json.dumps(mapper))
    if r.status_code in (201, 204):
        print("Created groups protocol mapper on client")
    else:
        print("Failed to create groups mapper:", r.status_code, r.text)


def enable_events(admin_token):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}"
    r = requests.get(url, headers={"Authorization": f"Bearer {admin_token}"})
    r.raise_for_status()
    realm = r.json()
    changes = False
    if not realm.get("eventsEnabled"):
        realm["eventsEnabled"] = True
        changes = True
    if not realm.get("adminEventsEnabled"):
        realm["adminEventsEnabled"] = True
        changes = True
    # set basic expiry/retention minimal configuration
    realm["eventsExpiration"] = realm.get("eventsExpiration", 86400)
    if changes:
        r2 = requests.put(url, headers={"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}, data=json.dumps(realm))
        r2.raise_for_status()
        print("Enabled realm events/admin events")
    else:
        print("Events already enabled")


def create_theme_skeleton():
    base = os.path.join(os.path.dirname(__file__), "..", "keycloak", "themes", "infotact")
    login_dir = os.path.join(base, "login")
    os.makedirs(login_dir, exist_ok=True)
    # minimal FreeMarker template
    login_ftl = os.path.join(login_dir, "login.ftl")
    if not os.path.exists(login_ftl):
        with open(login_ftl, "w", encoding="utf-8") as f:
            f.write("""<!DOCTYPE html>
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
""")
        print(f"Created theme template at {login_ftl}")
    props = os.path.join(base, "theme.properties")
    if not os.path.exists(props):
        with open(props, "w", encoding="utf-8") as f:
            f.write("""parent=base
styles=css/style.css
""")
        print(f"Created theme.properties at {props}")


def main():
    print("Completing project: applying Keycloak mappers, enabling events, creating theme skeleton")
    try:
        token = admin_token()
    except Exception as e:
        print("Failed to obtain admin token:", e)
        sys.exit(2)

    ensure_groups_mapper(token, "flask-app")
    enable_events(token)
    create_theme_skeleton()
    print("Done. Review Keycloak admin console for changes. Consider rotating admin credentials and fronting Keycloak with TLS and a protected admin proxy.")


if __name__ == '__main__':
    main()
