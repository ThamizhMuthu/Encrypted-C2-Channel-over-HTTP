"""
AES-256-GCM Encryption Module for C2 Demo (Educational VAPT Project)
=====================================================================

Algorithm : AES-256-GCM  (Galois/Counter Mode)
Key size  : 256 bits (32 bytes)
Nonce     : 96 bits  (12 bytes, random per message)
Tag       : 128 bits (16 bytes, appended by library)
Encoding  : Base64 (URL-safe alphabet via standard base64)

Wire format (base64-decoded):
  [ nonce (12 bytes) | ciphertext | GCM auth-tag (16 bytes) ]

The GCM auth-tag provides authenticated encryption – any tampering
with the ciphertext or nonce will cause decryption to raise InvalidTag,
so a separate HMAC is not needed.

Key storage:
  One shared 32-byte key is generated on first server start and written
  to  data/secret.key  as a base64 string.  The same key is embedded
  (as base64) into every generated agent script.  Both sides therefore
  share one symmetric key (symmetric pre-shared key model).

Usage (server side):
    from common.crypto import load_or_generate_key, encrypt, decrypt
    KEY = load_or_generate_key()
    token = encrypt(json_string, KEY)
    plain = decrypt(token, KEY)

Usage (agent side – key embedded as constant):
    KEY = base64.b64decode(AGENT_KEY_B64)
    token = _encrypt(payload_json_str, KEY)
    plain = _decrypt(token, KEY)
"""

import base64
import os
from pathlib import Path

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'cryptography' package is required. Install it with:\n"
        "  pip install cryptography"
    ) from exc

# Default key path (relative to project root)
KEY_PATH = Path(__file__).resolve().parent.parent / "data" / "secret.key"


# ---------------------------------------------------------------------------
# Key management
# ---------------------------------------------------------------------------

def load_or_generate_key(key_path: Path = KEY_PATH) -> bytes:
    """
    Load the AES-256 key from *key_path*.
    If the file does not exist, generate a fresh 32-byte key, save it, and
    return it.  Called once at server startup.
    """
    key_path.parent.mkdir(parents=True, exist_ok=True)
    if key_path.exists():
        raw = key_path.read_text(encoding="utf-8").strip()
        key = base64.b64decode(raw)
        if len(key) != 32:
            raise ValueError(f"Key at {key_path} is {len(key)} bytes; expected 32.")
        return key

    key = os.urandom(32)          # 256-bit random key
    key_path.write_text(base64.b64encode(key).decode(), encoding="utf-8")
    print(f"[crypto] New AES-256 key generated → {key_path}")
    return key


def load_key(key_path: Path = KEY_PATH) -> bytes:
    """
    Load and return the key without generating a new one.
    Raises FileNotFoundError if the key has not been created yet.
    """
    if not key_path.exists():
        raise FileNotFoundError(
            f"Encryption key not found at {key_path}. "
            "Start the server first so the key is generated."
        )
    return base64.b64decode(key_path.read_text(encoding="utf-8").strip())


def key_as_b64(key: bytes) -> str:
    """Return the key as a base64 string (for embedding in agent code)."""
    return base64.b64encode(key).decode()


# ---------------------------------------------------------------------------
# Encrypt / Decrypt
# ---------------------------------------------------------------------------

def encrypt(plaintext: str, key: bytes) -> str:
    """
    Encrypt *plaintext* with AES-256-GCM.

    Steps
    -----
    1. Generate a random 12-byte nonce.
    2. Encrypt + authenticate with AES-256-GCM (key must be 32 bytes).
       The library appends the 16-byte auth-tag to the ciphertext.
    3. Concatenate: nonce (12 B) || ciphertext+tag.
    4. Base64-encode and return as a plain ASCII string.

    Returns
    -------
    str  Base64-encoded token ready for JSON embedding.
    """
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)                              # fresh nonce every call
    ciphertext_and_tag = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext_and_tag).decode("utf-8")


def decrypt(token: str, key: bytes) -> str:
    """
    Decrypt a base64-encoded AES-256-GCM token produced by *encrypt()*.

    Raises
    ------
    cryptography.exceptions.InvalidTag
        If the ciphertext or nonce has been modified, or the wrong key is used.
        The caller should treat this as an authentication failure and discard
        the message.
    """
    raw = base64.b64decode(token)
    if len(raw) < 12 + 16:                             # nonce + min 1 byte + tag
        raise ValueError("Token too short to be a valid AES-256-GCM ciphertext.")
    nonce = raw[:12]
    ciphertext_and_tag = raw[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext_and_tag, None).decode("utf-8")
