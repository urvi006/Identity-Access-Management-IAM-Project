#!/usr/bin/env python3
"""Create a new master admin user in Keycloak and assign realm-admin role.

This script will:
- obtain an admin token using the current master admin credentials
- create a new user in the `master` realm with a generated password
- assign the `realm-admin` client role from `realm-management` to the new user

Usage: python scripts/create_master_admin.py

IMPORTANT: This script defaults to using the last-rotated admin password
printed earlier in the console. If you changed it, set environment variable
`KEYCLOAK_ADMIN_PASSWORD` before running.
"""
import os
import sys
import json
import secrets
import string
import requests

KEYCLOAK_BASE = os.environ.get("KEYCLOAK_BASE", "http://localhost:8080/auth")
ADMIN_USER = os.environ.get("KEYCLOAK_ADMIN", "admin")
# Default to the password printed earlier when admin was rotated
ADMIN_PASS = os.environ.get("KEYCLOAK_ADMIN_PASSWORD", "3#7Do6F6yno7_LZ52XsE")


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


def generate_password(length=20):
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def create_user(token, username, first_name="Admin", last_name="User", email=None):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users"
    payload = {
        "username": username,
        "enabled": True,
        "firstName": first_name,
        "lastName": last_name,
    }
    if email:
        payload['email'] = email
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(payload))
    if r.status_code not in (201, 204):
        raise RuntimeError(f"Failed to create user: {r.status_code} {r.text}")
    # location header ends with user id
    loc = r.headers.get('Location')
    if not loc:
        raise RuntimeError("No Location header returned for created user")
    user_id = loc.rstrip('/').split('/')[-1]
    return user_id


def set_user_password(token, user_id, password):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users/{user_id}/reset-password"
    payload = {"type": "password", "temporary": False, "value": password}
    r = requests.put(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(payload))
    r.raise_for_status()


def find_client(token, client_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/clients?clientId={client_id}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    items = r.json()
    return items[0] if items else None


def get_role(token, client_uuid, role_name):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/clients/{client_uuid}/roles/{role_name}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    return r.json()


def assign_client_role_to_user(token, user_id, client_uuid, role_repr):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users/{user_id}/role-mappings/clients/{client_uuid}"
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps([role_repr]))
    if r.status_code not in (204, 201):
        raise RuntimeError(f"Failed to assign role: {r.status_code} {r.text}")


def main():
    print("Creating master admin user...")
    try:
        token = admin_token()
    except Exception as e:
        print("Failed to obtain admin token:", e)
        sys.exit(2)

    username = "infotact-admin"
    password = generate_password()

    try:
        user_id = create_user(token, username, first_name="Infotact", last_name="Admin", email="admin@infotact.local")
    except RuntimeError as e:
        print("User creation failed, attempting to find existing user and reuse")
        # find existing user
        r = requests.get(f"{KEYCLOAK_BASE}/admin/realms/master/users?username={username}", headers={"Authorization": f"Bearer {token}"})
        r.raise_for_status()
        items = r.json()
        if items:
            user_id = items[0]['id']
        else:
            print("Could not create or locate user:", e)
            sys.exit(3)

    set_user_password(token, user_id, password)

    # find realm-management client
    client = find_client(token, 'realm-management')
    if not client:
        print("realm-management client not found in master realm; user created but roles not assigned")
        print(f"Username: {username}\nPassword: {password}")
        return
    client_uuid = client['id']
    role = get_role(token, client_uuid, 'realm-admin')
    assign_client_role_to_user(token, user_id, client_uuid, role)

    print("Created master admin user with realm-admin role:")
    print(f"Username: {username}")
    print(f"Password: {password}")
    print("Use these credentials at http://localhost:8080/auth/admin/ to sign in (master realm). Store password securely.")


if __name__ == '__main__':
    main()
