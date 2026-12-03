"""Lightweight HMAC-SHA256 Challenge-Response Authentication Framework.

This module provides primitive functions to perform zero-knowledge proof of a
pre-shared secret (PSK) using a challenge-response protocol:
1. Generates cryptographically strong, unpredictable nonces (challenges).
2. Computes HMAC-SHA256 digests over a challenge using a pre-shared secret.
3. Verifies responses in constant time (`hmac.compare_digest`) to prevent
   side-channel timing attacks.
4. Authenticates client process possession of the secret,
  not individual user identity.

THIS MODULE IS NOT SUITABLE FOR:
------------------------------------
1. Transport Security & Privacy:
   - This framework DOES NOT encrypt communication data.
   - It MUST be run over an encrypted transport (e.g., TLS) to prevent packet
     sniffing and post-authentication session hijacking.

2. Full Session Management:
   - It only authenticates a single exchange. It DOES NOT issue, sign, or manage
     post-authentication session tokens (e.g., JWTs, cookies, or TLS sessions).

3. User Password Authentication:
   - Do NOT use this as a replacement for password hashing algorithms (Argon2,
     bcrypt, PBKDF2) or PAKE protocols (Password-Authenticated Key Exchange).

4. Stateful Replay Attack Prevention (Out-of-the-box):
   - `generate_challenge_nonce()` produces nonces, but this module DOES NOT
     maintain server-side state.
   - The caller MUST maintain a server-side cache  of issued nonces,
     enforce short time-to-live (TTL) bounds, and mark nonces as consumed upon
     verification to prevent replay attacks.

5. Complex Multi-User / Enterprise Key Management:
   - It relies on simple environment variables for secrets, making it unsuitable
     for dynamic multi-tenant systems without wrapping it in a key management
     system (KMS) or database lookup.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets

DEFAULT_KEYNAME = "SHARED_SECRET"
MAX_TOKEN_LEN = 256
NONCE_BYTES = 16


def get_shared_secret(keyname: str = DEFAULT_KEYNAME) -> str:
    """Return the pre-shared secret from the environment.

    Args:
        keyname: Environment variable name holding the secret.

    Returns:
        Shared secret string.

    Raises:
        RuntimeError: If the environment variable is missing or empty.
    """
    secret = os.environ.get(keyname)
    if not secret:
        raise RuntimeError(f"FATAL: environment variable '{keyname}' not set.")
    return secret


def generate_challenge_nonce() -> str:
    """Generate a cryptographically strong per-connection nonce.

    Returns:
        Hex-encoded 32-character nonce string (16 random bytes).
    """
    return secrets.token_hex(NONCE_BYTES)


def compute_auth_response(challenge: str, keyname: str = DEFAULT_KEYNAME) -> str:
    """Compute the expected HMAC-SHA256 response for a challenge.

    The client proves possession of the shared secret by returning the
    HMAC of the server-provided challenge.

    Args:
        challenge: One-time server nonce.
        keyname: Environment variable name for the pre-shared secret.

    Returns:
        Hex-encoded HMAC-SHA256 digest.
    """
    secret = get_shared_secret(keyname).encode("utf-8")
    challenge_bytes = challenge.encode("utf-8")
    return hmac.new(secret, challenge_bytes, hashlib.sha256).hexdigest()


def verify_challenge_response(
        challenge: str, client_response: str, keyname: str = DEFAULT_KEYNAME, ) -> bool:
    """Verify a client response against the expected HMAC in constant time.

    Args:
        challenge: One-time server nonce.
        client_response: Client-provided hex digest.
        keyname: Environment variable name for the pre-shared secret.

    Returns:
        True if the response is valid, otherwise False.
    """
    if not challenge or not client_response:
        return False

    if not isinstance(client_response, str) or len(client_response) > MAX_TOKEN_LEN:
        return False

    try:
        expected = compute_auth_response(challenge, keyname=keyname)
    except RuntimeError:
        return False

    return hmac.compare_digest(expected, client_response)
