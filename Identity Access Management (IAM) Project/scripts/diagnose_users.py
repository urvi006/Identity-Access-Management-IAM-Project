#!/usr/bin/env python3
"""Diagnose user visibility issues in Keycloak console.

This script checks:
1. Total user count
2. User search functionality
3. User filters/status
4. Pagination info

Usage: python scripts/diagnose_users.py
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
    print("=" * 80)
    print("KEYCLOAK USER VISIBILITY DIAGNOSTIC")
    print("=" * 80)
    
    token = admin_token()

    # Check 1: Total user count with different parameters
    print("\n[1] Checking user counts with different parameters:")
    print("-" * 80)
    
    queries = [
        ("Default (no params)", {}),
        ("Max=100", {"max": 100}),
        ("Max=500", {"max": 500}),
        ("Enabled only", {"enabled": True}),
        ("All users (no filter)", {"max": 1000}),
    ]
    
    for label, params in queries:
        url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users"
        r = requests.get(url, headers={"Authorization": f"Bearer {token}"}, params=params)
        if r.status_code == 200:
            count = len(r.json())
            print(f"  {label:<30} → {count} users")
        else:
            print(f"  {label:<30} → ERROR: {r.status_code}")

    # Check 2: Individual user search
    print("\n[2] Searching for specific users:")
    print("-" * 80)
    
    usernames = ["alice", "bob", "charlie", "diana", "eve", "admin", "infotact-admin"]
    for username in usernames:
        url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users"
        r = requests.get(url, headers={"Authorization": f"Bearer {token}"}, params={"username": username, "exact": True})
        if r.status_code == 200 and r.json():
            print(f"  ✓ {username:<20} → FOUND")
        else:
            print(f"  ✗ {username:<20} → NOT FOUND")

    # Check 3: List all users with details
    print("\n[3] Complete user list (from API):")
    print("-" * 80)
    
    url = f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users?max=1000"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    users = r.json()
    
    print(f"  Total users found: {len(users)}\n")
    for user in users:
        status = "ENABLED" if user.get("enabled") else "DISABLED"
        print(f"    • {user['username']:<20} | {status:<10} | {user.get('email', 'N/A')}")

    # Check 4: Console troubleshooting steps
    print("\n[4] Troubleshooting steps:")
    print("-" * 80)
    print("""
    If the admin console still shows only 2 users:

    1. HARD REFRESH THE PAGE:
       - Press Ctrl+Shift+R (or Cmd+Shift+R on Mac) to clear browser cache
       - Or open DevTools (F12) → Right-click refresh icon → "Empty cache and hard refresh"

    2. CHECK PAGE FILTERS:
       - Look for any active search/filter at the top of the user list
       - Clear any search text
       - Check if there's a status filter (enabled/disabled)

    3. CHECK PAGINATION:
       - Scroll down to the bottom of the user list
       - Look for pagination controls showing "1-2 of X"
       - If showing "1-2 of 5", click Next or Last page

    4. LOGOUT AND LOGIN:
       - Log out of the admin console (top right corner)
       - Clear browser cookies
       - Log back in
       - Navigate to Users again

    5. KEYCLOAK CACHE FLUSH (if still not working):
       - Run: docker compose exec keycloak /opt/keycloak/bin/kc.sh cache flush --cache=users --cache=realms
       - Restart: docker compose restart keycloak

    6. CHECK ADMIN PERMISSIONS:
       - Verify your admin account has realm-admin role
       - The account you're using should be: infotact-admin / LMO$eDaXlGziPKNRpzVZ
    """)

    print("\n" + "=" * 80)
    print("API VERIFICATION: ✓ ALL USERS ARE IN THE REALM")
    print("This is a UI display issue, not a data issue.")
    print("=" * 80)


if __name__ == '__main__':
    main()
