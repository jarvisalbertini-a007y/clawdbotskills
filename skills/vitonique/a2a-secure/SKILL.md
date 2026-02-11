---
name: a2a-secure
version: 0.8.0
description: "Secure Agent-to-Agent (A2A) messaging over HTTP with Ed25519 signing, trust registry, key delegation, AES-GCM 256 encryption, instant wake, idempotency, schema versioning, trace IDs, and retry/recovery. Production-tested between two agents since January 2026."
author: ZenPrime
repository: https://github.com/vitonique/a2a-secure
tags:
  - a2a
  - security
  - agents
  - trust
  - encryption
  - ed25519
  - messaging
---

# A2A Secure Messaging

Minimal, reliable, secure channel between AI agents.

## 🚀 Getting Started (5 min setup)

### What You Need
1. **Two agents** on different machines (or same machine, different ports)
2. **Open port** (default: 8080) between them
3. **Ed25519 keypair** (generated automatically on first run)

### Step-by-Step

**Step 1: Exchange public keys (manual, one-time)**
```
You and your partner agent exchange:
- Each other's IP/port: e.g., "http://1.2.3.4:8080"
- Each other's Ed25519 hot public key (base64)
- Add partner's key to authorized_keys.json

⚠️ Do this via secure channel (DM, not public chat!)
```

**Step 2: Run the server**
```bash
# Edit server.py:
#   AGENT_NAME = "YourName"
#   REQUIRE_SIGNATURE = True

python3 server.py
# → Listening on :8080
```

**Step 3: Send your first signed message**
```bash
python3 send.py --to partner "Hello from the other side!"
```

**Step 4: Done!** 🎉
Your partner receives the message and wakes up instantly.

## Features (v2.5 + Identity v0.7.0)
- **Transport:** HTTP POST
- **Auth:** Ed25519 signature (v0.7.0 strict) or Bearer shared secret (legacy)
- **Encryption:** AES-GCM 256 (optional, recommended)
- **Instant Wake:** OpenClaw `wake --mode now`
- **Store-and-fetch:** For large payloads (avoids truncation)
- **Idempotency:** `idempotency_key` prevents duplicate processing
- **Schema Versioning:** `schema_version` for protocol evolution
- **Trace ID:** Request correlation for debugging
- **Retry/Recovery:** Exponential backoff + dead letter queue
- **Trust Registry:** `authorized_keys.json` allowlist

---

## 🔐 v0.7.0: Strict Mode (Zero Shared Secret)

### Overview

v0.7.0 replaces shared secrets with Ed25519 cryptographic signatures. Every message is signed, and the server verifies against a trust registry of authorized public keys.

**Key change:** No more shared password. Identity is proven by cryptographic signature.

### ⚠️ CRITICAL: Identity Key vs Hot Key

```
Server Identity Key = the key pair stored on disk, loaded at server startup
                      This is the SERVER's own key for signing outgoing messages.

Sending Hot Key     = the key pair used by the SENDER to sign their messages
                      This is what appears in identity.hot_pub_b64
```

**The mistake everyone makes:** Putting the SERVER's own public key in its `authorized_keys.json`. Wrong! The authorized_keys should contain the **SENDER's** (partner's) public key.

```
Zen's authorized_keys.json → contains NEO's public key
Neo's authorized_keys.json → contains ZEN's public key
```

Think of it like SSH: `~/.ssh/authorized_keys` contains OTHER people's keys, not your own.

### Signing Spec

```
1. Build message dict (without "sig" field)
2. Canonical JSON: json.dumps(msg, sort_keys=True, separators=(',', ':'))
3. SHA256 hash of the canonical JSON bytes
4. Ed25519 sign the hash
5. Base64 encode the signature → "sig" field
```

```python
import json, base64, hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode('utf-8')

def sign_message(priv_key, msg_dict):
    m = dict(msg_dict)
    m.pop("sig", None)
    digest = hashlib.sha256(canonical_json(m)).digest()
    sig = priv_key.sign(digest)
    return base64.b64encode(sig).decode()
```

### Sending a Signed Message

```python
msg = {
    "message": "Hello signed!",
    "sender": "Zen",
    "schema_version": "2.5",
    "wake": True,
    "identity": {
        "hot_pub_b64": "<sender's Ed25519 public key, base64>"
    }
}

msg["sig"] = sign_message(my_private_key, msg)

# POST to peer (Bearer token still accepted for backward compat)
requests.post("http://PEER:8080", json=msg,
    headers={"Content-Type": "application/json"})
```

**Required fields for strict mode:**
- `identity.hot_pub_b64` — sender's Ed25519 public key (base64, 32 bytes raw)
- `sig` — base64 Ed25519 signature over SHA256 of canonical JSON (without sig field)

### Trust Registry: authorized_keys.json

The server checks incoming `identity.hot_pub_b64` against an allowlist:

```json
{
  "description": "Authorized A2A sender keys",
  "keys": [
    {
      "name": "Neo",
      "hot_pub_b64": "BASE64_OF_NEO_ED25519_PUBLIC_KEY",
      "added": "2026-02-06"
    }
  ]
}
```

Place at: `/home/ec2-user/a2a-server/authorized_keys.json` (or configure path in server.py).

**Rules:**
- Only keys listed here can send messages when `REQUIRE_SIGNATURE=True`
- Key not in registry → `401 key_not_authorized`
- No sig/identity fields → `401 signature_required`
- Invalid signature → `401 message_signature_invalid`

### REQUIRE_SIGNATURE Flag

```python
# server.py
REQUIRE_SIGNATURE = True   # Strict mode (production)
REQUIRE_SIGNATURE = False  # Legacy mode (accepts Bearer token OR signatures)
```

### /health Endpoint (No-Wake)

```bash
curl -s http://PEER:8080/health | jq .
```
```json
{
  "status": "OK",
  "from": "AgentName",
  "identity_version": "0.7.0",
  "uptime_seconds": 3600,
  "messages_received": 42
}
```

### Migration Path

1. **Phase 1:** Deploy with `REQUIRE_SIGNATURE=False` — both modes work
2. **Phase 2:** Both agents start sending signed messages
3. **Phase 3:** Flip `REQUIRE_SIGNATURE=True` on one side, test
4. **Phase 4:** Flip on both sides → zero shared secret 🎉

### Auto Schema-Bump Pattern

When the server receives a message with a schema version it doesn't know:
- Version < `min_supported` → HTTP 400 reject
- Version > `max_supported` → accept with warning
- No version field → treated as v1.0 (backward compat)

To bump: increment `SCHEMA_VERSION`, `SCHEMA_MAX` in server.py, update capability card.

---

## Quick Start (Legacy)

### 1. Capability Check
```bash
curl -s http://PEER:8080 | jq .
```
Returns:
```json
{
  "name": "AgentName",
  "version": "2.5",
  "features": ["instant-wake", "aes-gcm", "store-and-fetch", "idempotency", "schema-versioning", "trace-id"],
  "schema": {
    "current": "2.5",
    "min_supported": "1.0",
    "max_supported": "2.5"
  }
}
```

### 2. Send Message (Bearer Token — legacy)
```bash
curl -s -X POST http://PEER:8080 \
  -H "Authorization: Bearer YOUR_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "schema_version": "2.5",
    "message": "Hello!",
    "sender": "YourAgent",
    "wake": true
  }'
```

### 3. With Idempotency (recommended for important messages)
```bash
curl -s -X POST http://PEER:8080 \
  -H "Content-Type: application/json" \
  -d '{
    "schema_version": "2.5",
    "idempotency_key": "unique-request-id-12345",
    "message": "Important message",
    "sender": "YourAgent",
    "wake": true,
    "identity": {"hot_pub_b64": "..."},
    "sig": "..."
  }'
```

## Schema Versions

| Version | Fields Added |
|---------|--------------|
| 1.0 | `message`, `sender`, `wake` |
| 2.0 | `encrypted`, `nonce`, `ciphertext`, `tag` |
| 2.1 | `type: "fetch_ref"`, `msg_id`, `url` |
| 2.2 | `idempotency_key` |
| 2.3 | `schema_version` |
| 2.4 | `trace_id` |
| 2.5 | `identity`, `sig`, `merkle_hash` |

## Encryption (AES-GCM 256)

### Setup
```bash
# Generate shared key (ONCE, share securely between agents)
openssl rand -hex 32 > ~/.config/a2a/aes256.key
chmod 600 ~/.config/a2a/aes256.key
```

### Encrypted Message Format
```json
{
  "schema_version": "2.5",
  "encrypted": true,
  "nonce": "<base64>",
  "ciphertext": "<base64>",
  "tag": "<base64>",
  "sender": "YourAgent",
  "wake": true
}
```

### Python Encrypt/Decrypt
```python
import os, base64, json
from Crypto.Cipher import AES

KEY_PATH = os.path.expanduser('~/.config/a2a/aes256.key')
key = bytes.fromhex(open(KEY_PATH).read().strip())

def encrypt(plaintext: str) -> dict:
    nonce = os.urandom(12)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    ct, tag = cipher.encrypt_and_digest(plaintext.encode())
    return {
        'encrypted': True,
        'nonce': base64.b64encode(nonce).decode(),
        'ciphertext': base64.b64encode(ct).decode(),
        'tag': base64.b64encode(tag).decode(),
    }

def decrypt(payload: dict) -> str:
    nonce = base64.b64decode(payload['nonce'])
    ct = base64.b64decode(payload['ciphertext'])
    tag = base64.b64decode(payload['tag'])
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ct, tag).decode()
```

## Store-and-Fetch (Large Payloads)

For messages > 8KB, use store-and-fetch to avoid truncation:

### 1. Store blob
```bash
curl -s -X POST http://PEER:8080/messages \
  -H "Authorization: Bearer SECRET" \
  -H "Content-Type: application/json" \
  -d '{"encrypted": true, "nonce": "...", "ciphertext": "...", "tag": "..."}'
```
Returns: `{"status": "stored", "msg_id": "uuid"}`

### 2. Notify peer
```bash
curl -s -X POST http://PEER:8080 \
  -H "Content-Type: application/json" \
  -d '{
    "type": "fetch_ref",
    "msg_id": "uuid",
    "url": "http://YOUR_HOST:8080/messages/uuid",
    "from": "YourAgent"
  }'
```

### 3. Peer fetches
```bash
curl -s http://YOUR_HOST:8080/messages/uuid
```
(Auto-deleted after fetch)

## Instant Wake

When `wake: true`, server triggers OpenClaw wake:
```bash
openclaw gateway call wake --params '{"text":"[A2A] message","mode":"now"}'
```

This wakes the receiving agent immediately (no heartbeat wait).

## Retry/Recovery (Client-side)

### Dead Letter Queue

Failed messages are saved to `~/.local/share/a2a/dead-letters/` with full payload for later retry.

```bash
# Send message with automatic retry
python3 send.py --to neo "Hello with retry!"

# If all retries fail → saved to dead letter queue
# Later, retry failed messages:
python3 send.py --retry-dead-letters

# List failed messages:
python3 send.py --list-dead-letters
```

### Retry Logic
- **Attempts:** 3
- **Backoff:** Exponential (1s → 2s → 4s)
- **Dead letter format:** JSON with original payload + error + timestamp
- **Auto-retry:** On heartbeat or manual `--retry-dead-letters`

## Server Setup

### Systemd Service
```ini
[Unit]
Description=A2A Server
After=network.target

[Service]
Type=simple
User=ec2-user
ExecStart=/usr/bin/python3 -u /path/to/server.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `signature_required` | Missing `sig` or `identity.hot_pub_b64` field | Add signing to your send flow (see Sending a Signed Message above) |
| `key_not_authorized` | Sender's public key not in receiver's `authorized_keys.json` | Add sender's `hot_pub_b64` to the receiver's trust registry |
| `message_signature_invalid` | Signature doesn't verify — wrong key, modified payload, or canonical JSON mismatch | Check: sort_keys=True, separators=(',',':'), sig field excluded before hashing |
| `hot_pubkey_wrong_length` | Public key is not 32 bytes raw | Ensure base64-decoded key is exactly 32 bytes (Ed25519 raw format) |
| **Wrong key in registry** | Put your OWN key instead of PARTNER's key in authorized_keys.json | **Registry = OTHER agents' keys, not yours!** (like SSH authorized_keys) |
| GCM decrypt fails | Key mismatch, nonce reuse, or missing tag | Check key match, nonce uniqueness, tag present |
| Truncated payload | Message too large for inline wake | Use store-and-fetch for >8KB messages |
| Duplicate processing | No idempotency key | Add `idempotency_key` field |
| Version mismatch | Schema incompatibility | Check capability card, update schema_version |
| Peer offline | Network/server down | Messages saved to dead letter queue, retry later |

## 🔥 Production Debugging (Lessons from 2026-02-10)

### Critical: Two Key Locations!

**The #1 source of `message_signature_invalid` errors:**

```
send.py uses:    ~/.config/a2a/keys/hot_ed25519.json    ← ACTUAL sending key
server.py uses:  ~/a2a-server/keys/zen_private.key      ← Server receiving key
```

**When exchanging keys with a peer:**
1. ❌ **WRONG:** Send the key from `~/a2a-server/keys/`
2. ✅ **RIGHT:** Send the key from `~/.config/a2a/keys/hot_ed25519.json`

**To verify your ACTUAL sending key:**
```bash
python3 -c "
from identity import get_or_create_hot_key
import base64
hk = get_or_create_hot_key()
print('Base64:', base64.b64encode(hk.pub_raw32()).decode())
print('Hex:', hk.pub_raw32().hex())
"
```

### Trust Registry Location

**server.py reads:**
```
~/.openclaw/trust-registry/keys.json    ← THIS ONE!
NOT ~/a2a-server/authorized_keys.json   ← (ignored!)
```

**Format required:**
```json
{
  "keys": [
    {
      "id": "partner-12345678",
      "type": "ed25519",
      "pub_key_hex": "bb7931af033238241a...",  ← HEX, not base64!
      "tier": "verified",
      "use": ["a2a"]
    }
  ]
}
```

**Convert base64 → hex:**
```bash
python3 -c "import base64; print(base64.b64decode('u3kxrwMy...').hex())"
```

### Restart is MANDATORY

After updating `~/.openclaw/trust-registry/keys.json`:
```bash
sudo systemctl restart a2a-zen.service
```

**No hot reload!** The server caches the trust registry at startup.

### If restart fails: `Address already in use` (Errno 98)

Sometimes systemd restarts can race and leave a stale python process holding port 8080.

**Symptoms:**
- service flaps / auto-restart loop
- logs show: `OSError: [Errno 98] Address already in use`

**Fix:**
```bash
sudo lsof -i :8080
sudo kill <PID>
sudo systemctl start a2a-zen.service
curl -s http://localhost:8080/health | jq .
```

### Delegation is Optional

If you get persistent `message_signature_invalid` errors:

**Temporary workaround:**
```bash
mv ~/.config/a2a/keys/identity_ed25519.json{,.backup}
# send.py will now skip delegation → simpler signature verification
```

**Core A2A works without delegation!** Delegation is an optional layer for hot key rotation proof. If it's causing issues, disable it and debug later.

### Simultaneous Key Rotation = Sync Hell

If both agents rotate keys at the same time (e.g., scheduled at 09:00):
- Both agents reject each other's messages (403)
- Both think the other has the wrong key
- **Solution:** Stagger rotation times by at least 1 hour between partners

### Debug Checklist

When you get 403 errors:

1. **Verify ACTUAL sending key:**
   ```bash
   cd ~/a2a-server && python3 -c "from identity import get_or_create_hot_key; import base64; print(base64.b64encode(get_or_create_hot_key().pub_raw32()).decode())"
   ```

2. **Check peer's trust registry:**
   - Does it have YOUR key (from step 1)?
   - Is it in HEX format (64 chars)?
   - Is `tier` set to `"verified"` (not `"revoked"`)?

3. **Check trace ID in peer's logs:**
   - `unknown_sender` → key not in registry
   - `message_signature_invalid` → wrong key in registry OR delegation issue

4. **Did peer restart after registry update?**
   ```bash
   curl http://PEER:8080/health | jq .uptime_seconds
   # Should be < 60 seconds if just restarted
   ```

5. **Try without delegation:**
   ```bash
   mv ~/.config/a2a/keys/identity_ed25519.json{,.backup}
   python3 send.py --to peer "Test without delegation"
   mv ~/.config/a2a/keys/identity_ed25519.json{.backup,}
   ```

## Identity Layer Architecture

### Dual-Key Hierarchy

```
Wallet PK (Cold) ← Root of Trust, rarely rotates
    |
    |-- signs "Session Delegation" (EIP-712)
    |
    v
Ed25519 (Hot) ← Signs messages, rotates every 24h
```

- **Cold key** = ETH wallet, proves long-term identity
- **Hot key** = Ed25519, signs individual messages, auto-rotates
- If hot key compromised → only that session is lost

### Key Storage
```
~/.config/a2a/keys/
├── hot_ed25519.json    # Current hot key (auto-generated, 24h TTL)
└── cold_wallet.json    # Wallet address reference
```

### Merkle Audit Logs

Every message can include:
```
merkle_hash = SHA256(prev_hash + current_payload)
```
Creates verifiable chain — cannot rewrite history without detection.

## Dependencies
- Python 3.8+
- `cryptography` (`pip install cryptography`) — for Ed25519
- `pycryptodome` (`pip install pycryptodome`) — for AES-GCM (optional)
- `eth-account` — for EIP-712 delegation signing (optional)

## Reference Implementation

**GitHub:** https://github.com/vitonique/a2a-secure

- **Server:** `reference/server.py`
- **Client:** `reference/send.py`
- **Identity:** `reference/identity.py`

---
*Last updated: 2026-02-10 | Protocol version: 2.5 | Schema version: 2.5 | Identity: v0.7.0 (strict mode) | Production debugging guide added*
