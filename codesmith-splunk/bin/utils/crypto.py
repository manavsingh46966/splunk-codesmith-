"""
Crypto utilities — Browser-side encryption helper + server-side key management
Web Crypto API encrypts in browser before data enters backend
"""

import os
import base64
import logging

logger = logging.getLogger('codesmith.crypto')


def generate_session_key() -> bytes:
    """Generate a random 256-bit session key"""
    return os.urandom(32)


def encode_key(key: bytes) -> str:
    return base64.b64encode(key).decode()


def decode_key(key_str: str) -> bytes:
    return base64.b64decode(key_str.encode())


# Browser-side encryption JS (injected into investigate panel for TEE flow)
BROWSER_CRYPTO_JS = """
async function encryptForTEE(plaintext) {
    const key = await window.crypto.subtle.generateKey(
        { name: 'AES-GCM', length: 256 },
        true,
        ['encrypt', 'decrypt']
    );
    const iv = window.crypto.getRandomValues(new Uint8Array(12));
    const encoded = new TextEncoder().encode(plaintext);
    const ciphertext = await window.crypto.subtle.encrypt(
        { name: 'AES-GCM', iv },
        key,
        encoded
    );
    const exportedKey = await window.crypto.subtle.exportKey('raw', key);
    return {
        ciphertext: btoa(String.fromCharCode(...new Uint8Array(ciphertext))),
        iv: btoa(String.fromCharCode(...iv)),
        key: btoa(String.fromCharCode(...new Uint8Array(exportedKey)))
    };
}
"""