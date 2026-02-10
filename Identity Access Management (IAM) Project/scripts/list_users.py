#!/usr/bin/env python3
"""List all users in a Keycloak realm with their groups and roles.

Usage: python scripts/list_users.py
"""
import os
import json
import requests

KEYCLOAK_BASE = os.environ.get("KEYCLOAK_BASE", "http://localhost:8080/auth")
REALM = os.environ.get("KEYCLOAK_REALM", "Infotact")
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


def main():
    print("Fetching all users in Infotact realm...")
    token = admin_token()

    # Get all users
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users?max=100"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    users = r.json()

    print(f"\nTotal users: {len(users)}\n")
    print("=" * 100)
    print(f"{'Username':<20} {'Email':<35} {'First Name':<15} {'Last Name':<15} {'Enabled':<10}")
    print("=" * 100)

    for user in users:
        username = user.get('username', 'N/A')
        email = user.get('email', 'N/A')
        first_name = user.get('firstName', 'N/A')
        last_name = user.get('lastName', 'N/A')
        enabled = "Yes" if user.get('enabled', False) else "No"
        print(f"{username:<20} {email:<35} {first_name:<15} {last_name:<15} {enabled:<10}")

    print("\n" + "=" * 100)
    print("User Details with Groups and Roles:")
    print("=" * 100)

    for user in users:
        user_id = user['id']
        username = user.get('username', 'N/A')
        
        # Get user's groups
        groups_url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}/groups"
        groups_r = requests.get(groups_url, headers={"Authorization": f"Bearer {token}"})
        groups = groups_r.json() if groups_r.status_code == 200 else []
        
        # Get user's realm roles
        roles_url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}/role-mappings/realm"
        roles_r = requests.get(roles_url, headers={"Authorization": f"Bearer {token}"})
        roles = roles_r.json() if roles_r.status_code == 200 else []

        print(f"\n{username.upper()}")
        print(f"  Email:    {user.get('email', 'N/A')}")
        print(f"  Enabled:  {user.get('enabled', False)}")
        
        if groups:
            print(f"  Groups:   {', '.join([g['name'] for g in groups])}")
        else:
            print(f"  Groups:   (none)")
        
        if roles:
            print(f"  Roles:    {', '.join([r['name'] for r in roles])}")
        else:
            print(f"  Roles:    (none)")


if __name__ == '__main__':
    main()
