#!/usr/bin/env python3
"""Rotate master admin password and enable TOTP required action for Developers group.

This script will:
- obtain an admin token from the current master admin
- reset the master `admin` password to a strong random value and print it
- find the `Developers` group in the `Infotact` realm and add the required action
  `CONFIGURE_TOTP` to each member so they must enroll OTP at next login.

Usage:
  python scripts\rotate_admin_and_enable_mfa.py

Note: Requires `requests`.
"""
import os
import sys
import json
import secrets
import string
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


def find_master_admin_user(token):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users?username=admin"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    items = r.json()
    for u in items:
        if u.get("username") == "admin":
            return u
    return None


def reset_user_password_master(token, user_id, new_password):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users/{user_id}/reset-password"
    payload = {
        "type": "password",
        "temporary": False,
        "value": new_password
    }
    r = requests.put(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(payload))
    r.raise_for_status()


def find_group(token, group_name):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/groups"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    for g in r.json():
        if g.get("name") == group_name:
            return g
    return None


def list_group_members(token, group_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/groups/{group_id}/members"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    return r.json()


def get_user(token, user_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    return r.json()


def update_user(token, user_id, user_repr):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}"
    r = requests.put(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(user_repr))
    r.raise_for_status()


def generate_password(length=20):
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def main():
    print("Rotating master admin password and enabling TOTP required action for Developers group members")
    try:
        token = admin_token()
    except Exception as e:
        print("Failed to obtain admin token:", e)
        sys.exit(2)

    # rotate master admin password
    admin_user = find_master_admin_user(token)
    if not admin_user:
        print("Master admin user 'admin' not found")
    else:
        new_pw = generate_password()
        reset_user_password_master(token, admin_user['id'], new_pw)
        print("Rotated master 'admin' password. New password (store securely):")
        print(new_pw)

    # enable TOTP required action for Developers group members
    group = find_group(token, "Developers")
    if not group:
        print("Group 'Developers' not found in realm. No changes made for MFA.")
        return
    members = list_group_members(token, group['id'])
    if not members:
        print("Group 'Developers' has no members")
        return
    for m in members:
        user = get_user(token, m['id'])
        req = user.get('requiredActions', []) or []
        if 'CONFIGURE_TOTP' not in req:
            req.append('CONFIGURE_TOTP')
            user['requiredActions'] = req
            update_user(token, user['id'], user)
            print(f"Added CONFIGURE_TOTP required action to user {user.get('username')} ({user.get('id')})")
        else:
            print(f"User {user.get('username')} already has CONFIGURE_TOTP")

    print("Done. Users in Developers group will be prompted to configure TOTP at next login.")


if __name__ == '__main__':
    main()
