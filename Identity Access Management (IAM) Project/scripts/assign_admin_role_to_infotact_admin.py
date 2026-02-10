#!/usr/bin/env python3
"""Assign an administrative role to the 'infotact-admin' user in master realm.

This script will:
- obtain an admin token using current master admin credentials
- locate the user 'infotact-admin' in the master realm
- attempt to find a realm role named 'admin' and assign it
- if not present, attempt to find the client 'realm-management' and assign
  its 'realm-admin' role to the user
"""
import os
import sys
import json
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


def find_user(token, username):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users?username={username}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    items = r.json()
    return items[0] if items else None


def find_realm_role(token, role_name):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/roles/{role_name}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    if r.status_code == 200:
        return r.json()
    return None


def assign_realm_role_to_user(token, user_id, role_repr):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users/{user_id}/role-mappings/realm"
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps([role_repr]))
    r.raise_for_status()


def find_client(token, client_id):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/clients?clientId={client_id}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    items = r.json()
    return items[0] if items else None


def get_client_role(token, client_uuid, role_name):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/clients/{client_uuid}/roles/{role_name}"
    r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    if r.status_code == 200:
        return r.json()
    return None


def assign_client_role_to_user(token, user_id, client_uuid, role_repr):
    url = f"{KEYCLOAK_BASE}/admin/realms/master/users/{user_id}/role-mappings/clients/{client_uuid}"
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps([role_repr]))
    r.raise_for_status()


def main():
    print("Assigning admin role to 'infotact-admin' in master realm")
    token = admin_token()
    user = find_user(token, 'infotact-admin')
    if not user:
        print("User 'infotact-admin' not found in master realm")
        sys.exit(1)
    user_id = user['id']

    # try realm role 'admin'
    realm_role = find_realm_role(token, 'admin')
    if realm_role:
        print("Found realm role 'admin', assigning to user")
        assign_realm_role_to_user(token, user_id, realm_role)
        print("Assigned realm 'admin' to infotact-admin")
        return

    # try client role realm-management:realm-admin
    client = find_client(token, 'realm-management')
    if client:
        client_uuid = client['id']
        role = get_client_role(token, client_uuid, 'realm-admin')
        if role:
            print("Found client role realm-management:realm-admin, assigning to user")
            assign_client_role_to_user(token, user_id, client_uuid, role)
            print("Assigned realm-admin client role to infotact-admin")
            return

    print("Could not find suitable admin role to assign. Inspect master realm roles/clients manually.")


if __name__ == '__main__':
    main()
