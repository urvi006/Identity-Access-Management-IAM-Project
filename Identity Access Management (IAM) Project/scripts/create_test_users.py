#!/usr/bin/env python3
"""Create multiple test users and assign them to groups in Infotact realm.

This script will create:
- bob (AdminTeam group → Admin role)
- charlie (Developers group → Developer role)
- diana (Viewers group → Viewer role)
- eve (Developers group → Developer role, with TOTP required)

Usage: python scripts/create_test_users.py
"""
import os
import sys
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


def create_user(token, username, email, first_name="Test", last_name="User", password="TempPassword123!"):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users"
    payload = {
        "username": username,
        "email": email,
        "firstName": first_name,
        "lastName": last_name,
        "enabled": True,
    }
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(payload))
    if r.status_code not in (201, 204):
        print(f"Warning: User creation for {username} returned {r.status_code}")
        if r.status_code == 409:
            print(f"  (User already exists)")
            return None
        print(f"  Error: {r.text}")
        return None
    loc = r.headers.get('Location')
    if loc:
        user_id = loc.rstrip('/').split('/')[-1]
        return user_id
    return None


def set_password(token, user_id, password):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}/reset-password"
    payload = {"type": "password", "temporary": False, "value": password}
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


def add_user_to_group(token, user_id, group_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}/groups/{group_id}"
    r = requests.put(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()


def get_user(token, user_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    return r.json()


def update_user(token, user_id, user_repr):
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}"
    r = requests.put(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(user_repr))
    r.raise_for_status()


def main():
    print("Creating test users in Infotact realm...")
    token = admin_token()

    # Define users: (username, email, first_name, last_name, password, group, totp_required)
    users = [
        ("bob", "bob@infotact.local", "Bob", "Admin", "BobPassword123!", "AdminTeam", False),
        ("charlie", "charlie@infotact.local", "Charlie", "Developer", "CharliePassword123!", "Developers", False),
        ("diana", "diana@infotact.local", "Diana", "Viewer", "DianaPassword123!", "Viewers", False),
        ("eve", "eve@infotact.local", "Eve", "Engineer", "EvePassword123!", "Developers", True),
    ]

    created_users = []

    for username, email, first_name, last_name, password, group_name, totp_required in users:
        print(f"\nCreating user: {username}")

        # Create user
        user_id = create_user(token, username, email, first_name, last_name, password)
        if not user_id:
            print(f"  Skipping {username}")
            continue

        # Set password
        set_password(token, user_id, password)
        print(f"  ✓ User created and password set")

        # Add to group
        group = find_group(token, group_name)
        if group:
            add_user_to_group(token, user_id, group["id"])
            print(f"  ✓ Added to group: {group_name}")
        else:
            print(f"  Warning: Group {group_name} not found")

        # Add TOTP required action if needed
        if totp_required:
            user = get_user(token, user_id)
            req = user.get('requiredActions', []) or []
            if 'CONFIGURE_TOTP' not in req:
                req.append('CONFIGURE_TOTP')
                user['requiredActions'] = req
                update_user(token, user_id, user)
                print(f"  ✓ CONFIGURE_TOTP required action added")

        created_users.append({
            "username": username,
            "email": email,
            "group": group_name,
            "password": password,
            "totp_required": totp_required,
        })

    print("\n" + "=" * 70)
    print("Test Users Created Successfully")
    print("=" * 70)
    print("\nUser Summary:")
    print(f"{'Username':<15} {'Email':<30} {'Group':<15} {'TOTP':<8}")
    print("-" * 70)
    for user in created_users:
        totp = "Required" if user["totp_required"] else "Optional"
        print(f"{user['username']:<15} {user['email']:<30} {user['group']:<15} {totp:<8}")

    print("\n" + "=" * 70)
    print("Credentials for Testing:")
    print("=" * 70)
    for user in created_users:
        print(f"\n{user['username'].upper()}")
        print(f"  Email:    {user['email']}")
        print(f"  Password: {user['password']}")
        print(f"  Group:    {user['group']}")
        if user['totp_required']:
            print(f"  TOTP:     REQUIRED on first login")

    print("\n" + "=" * 70)
    print("Next Steps:")
    print("=" * 70)
    print("1. Test each user login at http://localhost:5000/login")
    print("2. Verify role claims in access token")
    print("3. Verify group membership in token claims")
    print("4. For TOTP users (eve): Enroll authenticator app on first login")
    print("=" * 70)


if __name__ == '__main__':
    main()
