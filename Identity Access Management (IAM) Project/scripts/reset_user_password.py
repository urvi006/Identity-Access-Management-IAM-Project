#!/usr/bin/env python3
"""Reset a user's password in a given Keycloak realm (defaults to master).

Usage: python scripts/reset_user_password.py --username infotact-admin --realm master
"""
import os
import sys
import json
import argparse
import secrets
import string
import requests

KEYCLOAK_BASE = os.environ.get("KEYCLOAK_BASE", "http://localhost:8080/auth")
ADMIN_USER = os.environ.get("KEYCLOAK_ADMIN", "admin")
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


def find_user(token, realm, username):
    url = f"{KEYCLOAK_BASE}/admin/realms/{realm}/users?username={username}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    items = r.json()
    return items[0] if items else None


def reset_password(token, realm, user_id, new_password):
    url = f"{KEYCLOAK_BASE}/admin/realms/{realm}/users/{user_id}/reset-password"
    payload = {"type": "password", "temporary": False, "value": new_password}
    r = requests.put(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(payload))
    r.raise_for_status()


def generate_password(length=20):
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--username', required=True)
    p.add_argument('--realm', default='master')
    args = p.parse_args()

    try:
        token = admin_token()
    except Exception as e:
        print("Failed to obtain admin token:", e)
        sys.exit(2)

    user = find_user(token, args.realm, args.username)
    if not user:
        print(f"User {args.username} not found in realm {args.realm}")
        sys.exit(3)
    new_pw = generate_password()
    reset_password(token, args.realm, user['id'], new_pw)
    print(f"Password for user {args.username} in realm {args.realm} reset to:\n{new_pw}")


if __name__ == '__main__':
    main()
