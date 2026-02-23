#!/bin/bash
# Granola MCP OAuth setup script
# Performs full OAuth 2.0 PKCE flow with dynamic client registration
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_DIR="$(dirname "$SCRIPT_DIR")/../config"
mkdir -p "$CONFIG_DIR"

OAUTH_FILE="$CONFIG_DIR/granola_oauth.json"
MCPORTER_CONFIG="$CONFIG_DIR/mcporter.json"
REDIRECT_URI="http://127.0.0.1:9876/callback"
SCOPE="openid email profile offline_access"

echo "Discovering OAuth endpoints..."
METADATA=$(curl -s https://mcp.granola.ai/.well-known/oauth-authorization-server)
AUTH_ENDPOINT=$(echo "$METADATA" | python3 -c "import sys,json; print(json.load(sys.stdin)['authorization_endpoint'])")
TOKEN_ENDPOINT=$(echo "$METADATA" | python3 -c "import sys,json; print(json.load(sys.stdin)['token_endpoint'])")
REG_ENDPOINT=$(echo "$METADATA" | python3 -c "import sys,json; print(json.load(sys.stdin)['registration_endpoint'])")

echo "Registering OAuth client..."
REG_RESPONSE=$(curl -s -X POST "$REG_ENDPOINT" \
  -H "Content-Type: application/json" \
  -d "{\"client_name\":\"OpenClaw Granola\",\"redirect_uris\":[\"$REDIRECT_URI\"],\"grant_types\":[\"authorization_code\",\"refresh_token\"],\"response_types\":[\"code\"],\"token_endpoint_auth_method\":\"none\"}")
CLIENT_ID=$(echo "$REG_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['client_id'])")
echo "Client ID: $CLIENT_ID"

# Generate PKCE
CODE_VERIFIER=$(python3 -c "import secrets; print(secrets.token_urlsafe(64)[:128])")
CODE_CHALLENGE=$(printf '%s' "$CODE_VERIFIER" | openssl dgst -sha256 -binary | base64 | tr '+/' '-_' | tr -d '=')
STATE=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")

AUTH_URL="${AUTH_ENDPOINT}?response_type=code&client_id=${CLIENT_ID}&redirect_uri=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$REDIRECT_URI'))")&scope=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$SCOPE'))")&state=${STATE}&code_challenge=${CODE_CHALLENGE}&code_challenge_method=S256"

echo "Opening browser for Granola sign-in..."
open "$AUTH_URL" 2>/dev/null || xdg-open "$AUTH_URL" 2>/dev/null || echo "Open this URL: $AUTH_URL"

echo "Waiting for OAuth callback on port 9876..."
RESPONSE=$(python3 -c "
import http.server, urllib.parse, sys, json
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        self.send_response(200); self.send_header('Content-Type','text/html'); self.end_headers()
        self.wfile.write(b'<h1>Auth complete! You can close this tab.</h1>')
        print(json.dumps({'code': p.get('code',[None])[0]})); sys.stdout.flush()
    def log_message(self, *a): pass
http.server.HTTPServer(('127.0.0.1', 9876), H).handle_request()
")
CODE=$(echo "$RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['code'])")
echo "Got auth code."

echo "Exchanging for tokens..."
TOKEN_RESPONSE=$(curl -s -X POST "$TOKEN_ENDPOINT" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=authorization_code&code=${CODE}&redirect_uri=${REDIRECT_URI}&client_id=${CLIENT_ID}&code_verifier=${CODE_VERIFIER}")

ACCESS_TOKEN=$(echo "$TOKEN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
REFRESH_TOKEN=$(echo "$TOKEN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('refresh_token',''))")
EXPIRES_IN=$(echo "$TOKEN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('expires_in', 21600))")

# Save OAuth creds
python3 -c "
import json
json.dump({
    'client_id': '$CLIENT_ID',
    'token_endpoint': '$TOKEN_ENDPOINT',
    'refresh_token': '$REFRESH_TOKEN',
    'access_token': '$ACCESS_TOKEN',
    'expires_in': $EXPIRES_IN
}, open('$OAUTH_FILE', 'w'), indent=2)
"

# Update mcporter config
if [ -f "$MCPORTER_CONFIG" ]; then
    python3 -c "
import json
mc = json.load(open('$MCPORTER_CONFIG'))
mc.setdefault('mcpServers', {})['granola'] = {
    'baseUrl': 'https://mcp.granola.ai/mcp',
    'headers': {'Authorization': 'Bearer $ACCESS_TOKEN'}
}
json.dump(mc, open('$MCPORTER_CONFIG', 'w'), indent=2)
"
else
    mcporter config add granola --url https://mcp.granola.ai/mcp --header "Authorization=Bearer $ACCESS_TOKEN"
fi

echo "OK: Granola MCP configured. Token expires in ${EXPIRES_IN}s."
echo "Run: mcporter list granola --schema  to verify."
