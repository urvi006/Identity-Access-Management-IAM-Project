#!/usr/bin/env python3
"""Remove TOTP credentials from a user and clear CONFIGURE_TOTP required action.

Usage: python scripts/reset_totp.py --username alice --realm Infotact
"""
import os
import sys
import json
import argparse
import requests

KEYCLOAK_BASE = os.environ.get("KEYCLOAK_BASE", "http://localhost:8080/auth")
ADMIN_USER = os.environ.get("KEYCLOAK_ADMIN", "admin")
ADMIN_PASS = os.environ.get("KEYCLOAK_ADMIN_PASSWORD", "3#7Do6F6yno7_LZ52XsE")


def admin_token(realm="master"):
    url = f"{KEYCLOAK_BASE}/realms/{realm}/protocol/openid-connect/token"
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


def delete_user_credentials(token, realm, user_id, cred_type):
    """Delete specific credential type (e.g., otp, password)."""
    url = f"{KEYCLOAK_BASE}/admin/realms/{realm}/users/{user_id}/credentials?type={cred_type}"
    r = requests.delete(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()


def get_user(token, realm, user_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/{realm}/users/{user_id}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    return r.json()


def update_user(token, realm, user_id, user_repr):
    url = f"{KEYCLOAK_BASE}/admin/realms/{realm}/users/{user_id}"
    r = requests.put(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(user_repr))
    r.raise_for_status()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--username', required=True)
    p.add_argument('--realm', default='Infotact')
    args = p.parse_args()

    token = admin_token()
    user = find_user(token, args.realm, args.username)
    if not user:
        print(f"User {args.username} not found in realm {args.realm}")
        sys.exit(1)

    user_id = user['id']

    # Delete OTP credentials
    try:
        delete_user_credentials(token, args.realm, user_id, 'otp')
        print(f"Deleted OTP credentials for {args.username}")
    except Exception as e:
        print(f"Warning: could not delete OTP: {e}")

    # Remove CONFIGURE_TOTP required action
    user = get_user(token, args.realm, user_id)
    req = user.get('requiredActions', []) or []
    if 'CONFIGURE_TOTP' in req:
        req.remove('CONFIGURE_TOTP')
        user['requiredActions'] = req
        update_user(token, args.realm, user_id, user)
        print(f"Removed CONFIGURE_TOTP required action from {args.username}")
    else:
        print(f"CONFIGURE_TOTP not present for {args.username}")

    print("\nDone. User can now re-enroll TOTP on next login.")


if __name__ == '__main__':
    main()
