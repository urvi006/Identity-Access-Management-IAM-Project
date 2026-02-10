from flask import Flask, redirect, request, session, url_for, jsonify
import requests
import os
from urllib.parse import urlencode

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET', 'dev-secret')

KEYCLOAK_BASE = os.environ.get('KEYCLOAK_BASE', 'http://localhost:8080/auth')
REALM = os.environ.get('KEYCLOAK_REALM', 'Infotact')
CLIENT_ID = os.environ.get('OIDC_CLIENT_ID', 'flask-app')
CLIENT_SECRET = os.environ.get('OIDC_CLIENT_SECRET', 'flask-secret')
REDIRECT_URI = os.environ.get('OIDC_REDIRECT', 'http://localhost:5000/callback')


def discovery():
    url = f"{KEYCLOAK_BASE}/realms/{REALM}/.well-known/openid-configuration"
    r = requests.get(url)
    r.raise_for_status()
    return r.json()


@app.route('/')
def index():
    token = session.get('access_token')
    if token:
        return jsonify({'message': 'Logged in', 'access_token': token})
    return '<a href="/login">Login with Keycloak</a>'


@app.route('/login')
def login():
    config = discovery()
    auth_endpoint = config['authorization_endpoint']
    params = {
        'client_id': CLIENT_ID,
        'redirect_uri': REDIRECT_URI,
        'response_type': 'code',
        'scope': 'openid profile email'
    }
    return redirect(auth_endpoint + '?' + urlencode(params))


@app.route('/callback')
def callback():
    code = request.args.get('code')
    if not code:
        return 'No code in callback', 400
    config = discovery()
    token_endpoint = config['token_endpoint']
    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': REDIRECT_URI,
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET
    }
    r = requests.post(token_endpoint, data=data)
    if r.status_code != 200:
        return f'Token exchange failed: {r.text}', 400
    tokens = r.json()
    session['access_token'] = tokens.get('access_token')
    session['id_token'] = tokens.get('id_token')
    # Optionally fetch userinfo
    userinfo = requests.get(config['userinfo_endpoint'], headers={'Authorization': f"Bearer {tokens.get('access_token')}"}).json()
    return jsonify({'tokens': tokens, 'userinfo': userinfo})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
