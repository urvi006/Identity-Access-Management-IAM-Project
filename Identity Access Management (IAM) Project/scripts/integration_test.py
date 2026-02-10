#!/usr/bin/env python3
import requests
import time
import sys
import base64
import json
from urllib.parse import urlparse, parse_qs, urlencode
from bs4 import BeautifulSoup

KEYCLOAK_BASE = 'http://localhost:8080/auth'
REALM = 'Infotact'
ADMIN_USER = 'admin'
ADMIN_PW = 'ChangeMeAdmin!123'
CLIENT_ID = 'flask-app'
CLIENT_SECRET = 'flask-secret'
TEST_USER = 'alice'
TEST_PW = 'Password123!'

def wait_for_discovery(timeout=60):
    url = f"{KEYCLOAK_BASE}/realms/{REALM}/.well-known/openid-configuration"
    end = time.time() + timeout
    while time.time() < end:
        try:
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError('Keycloak discovery not available')

def admin_token():
    url = f"{KEYCLOAK_BASE}/realms/master/protocol/openid-connect/token"
    r = requests.post(url, data={
        'grant_type':'password','client_id':'admin-cli',
        'username':ADMIN_USER,'password':ADMIN_PW
    })
    r.raise_for_status()
    return r.json()['access_token']

def ensure_user(admin_tk):
    headers = {'Authorization': f'Bearer {admin_tk}', 'Content-Type':'application/json'}
    # check existing
    r = requests.get(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users?username={TEST_USER}", headers=headers)
    r.raise_for_status()
    if r.json():
        uid = r.json()[0]['id']
    else:
        payload = {'username': TEST_USER, 'enabled': True, 'email': f'{TEST_USER}@example.com'}
        rc = requests.post(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users", headers=headers, json=payload)
        rc.raise_for_status()
        loc = rc.headers['Location']
        uid = loc.rstrip('/').split('/')[-1]
    # set password
    pw = {'type':'password','temporary':False,'value':TEST_PW}
    rc2 = requests.put(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{uid}/reset-password", headers=headers, json=pw)
    rc2.raise_for_status()
    return uid

def ensure_realm_role(admin_tk, role_name):
    headers = {'Authorization': f'Bearer {admin_tk}', 'Content-Type':'application/json'}
    # check existing roles
    r = requests.get(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/roles/{role_name}", headers=headers)
    if r.status_code == 200:
        return True
    # create role
    rc = requests.post(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/roles", headers=headers, json={'name': role_name})
    rc.raise_for_status()
    return True

def ensure_group_and_assign_role(admin_tk, group_name, role_name):
    headers = {'Authorization': f'Bearer {admin_tk}', 'Content-Type':'application/json'}
    # check group
    r = requests.get(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/groups?search={group_name}", headers=headers)
    r.raise_for_status()
    groups = r.json()
    if groups:
        gid = groups[0]['id']
    else:
        rc = requests.post(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/groups", headers=headers, json={'name': group_name})
        rc.raise_for_status()
        gid = rc.headers['Location'].rstrip('/').split('/')[-1]
    # fetch role representation
    role = requests.get(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/roles/{role_name}", headers=headers).json()
    # assign role to group
    requests.post(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/groups/{gid}/role-mappings/realm", headers=headers, json=[role]).raise_for_status()
    return gid

def add_user_to_group(admin_tk, user_id, group_id):
    headers = {'Authorization': f'Bearer {admin_tk}', 'Content-Type':'application/json'}
    requests.put(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/users/{user_id}/groups/{group_id}", headers=headers).raise_for_status()

def ensure_groups_mapper_for_client(admin_tk, client_admin_id):
    headers = {'Authorization': f'Bearer {admin_tk}', 'Content-Type':'application/json'}
    # Create a protocol mapper for groups claim
    mapper = {
        'name': 'groups',
        'protocol': 'openid-connect',
        'protocolMapper': 'group-membership-mapper',
        'config': {
            'full.path': 'false',
            'id.token.claim': 'true',
            'access.token.claim': 'true',
            'userinfo.token.claim': 'true',
            'claim.name': 'groups'
        }
    }
    # list existing mappers to avoid duplicates
    mappers = requests.get(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/clients/{client_admin_id}/protocol-mappers/models", headers=headers)
    mappers.raise_for_status()
    for m in mappers.json():
        if m.get('name') == 'groups':
            return True
    r = requests.post(f"{KEYCLOAK_BASE}/admin/realms/{REALM}/clients/{client_admin_id}/protocol-mappers/models", headers=headers, json=mapper)
    r.raise_for_status()
    return True

def perform_auth_code_flow(discovery):
    session = requests.Session()
    auth_url = discovery['authorization_endpoint']
    params = {
        'client_id': CLIENT_ID,
        'redirect_uri': 'http://localhost:5000/callback',
        'response_type': 'code',
        'scope': 'openid profile email'
    }
    # GET login screen
    r = session.get(auth_url, params=params, allow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser')
    form = soup.find('form')
    if not form:
        raise RuntimeError('Login form not found')
    action = form.get('action')
    inputs = {}
    for inp in form.find_all('input'):
        name = inp.get('name')
        if not name:
            continue
        value = inp.get('value', '')
        inputs[name] = value
    # set credentials
    if 'username' in inputs:
        inputs['username'] = TEST_USER
    else:
        inputs['username'] = TEST_USER
    inputs['password'] = TEST_PW

    post_url = action if action.startswith('http') else (KEYCLOAK_BASE + action)
    post_resp = session.post(post_url, data=inputs, allow_redirects=False)
    # expect Location header with redirect to redirect_uri including code
    if 'Location' not in post_resp.headers:
        raise RuntimeError('No redirect after login')
    loc = post_resp.headers['Location']
    parsed = urlparse(loc)
    qs = parse_qs(parsed.query)
    if 'code' not in qs:
        raise RuntimeError('No code in redirect')
    code = qs['code'][0]
    return code

def exchange_code(discovery, code):
    tok = discovery['token_endpoint']
    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': 'http://localhost:5000/callback',
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET
    }
    r = requests.post(tok, data=data)
    r.raise_for_status()
    return r.json()

def decode_jwt_no_verify(token):
    parts = token.split('.')
    if len(parts) < 2:
        return {}
    payload = parts[1]
    # pad
    rem = len(payload) % 4
    if rem:
        payload += '=' * (4 - rem)
    decoded = base64.urlsafe_b64decode(payload)
    return json.loads(decoded)

def main():
    print('Waiting for Keycloak...')
    discovery = wait_for_discovery()
    print('Got discovery')
    admin_tk = admin_token()
    print('Admin token obtained')
    uid = ensure_user(admin_tk)
    print('Test user ensured, id=', uid)
    code = perform_auth_code_flow(discovery)
    print('Got auth code')
    tokens = exchange_code(discovery, code)
    print('Token response:')
    print(json.dumps(tokens, indent=2))
    at = tokens.get('access_token')
    if at:
        claims = decode_jwt_no_verify(at)
        print('\nDecoded access token claims (no verify):')
        print(json.dumps(claims, indent=2))

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('ERROR:', e)
        sys.exit(1)
