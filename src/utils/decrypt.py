"""
A2H CORPORATION — AES-CBC Encrypt / Decrypt
"""
import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
from src.config.config import AES_CONFIG


class AESUtils:
    def __init__(self):
        self.key = base64.b64decode(AES_CONFIG["key_base64"])
        self.iv  = base64.b64decode(AES_CONFIG["iv_base64"])

    # ── internal helpers ──────────────────────────────────────────────────────
    def _cipher(self):
        return Cipher(algorithms.AES(self.key), modes.CBC(self.iv),
                      backend=default_backend())

    @staticmethod
    def _pkcs7_pad(data: bytes) -> bytes:
        p = padding.PKCS7(128).padder()
        return p.update(data) + p.finalize()

    @staticmethod
    def _pkcs7_unpad(data: bytes) -> bytes:
        u = padding.PKCS7(128).unpadder()
        return u.update(data) + u.finalize()

    # ── public API ────────────────────────────────────────────────────────────
    def encrypt_aes_cbc(self, data) -> bytes:
        if isinstance(data, str):
            data = data.encode("utf-8")
        enc = self._cipher().encryptor()
        return enc.update(self._pkcs7_pad(data)) + enc.finalize()

    def decrypt_aes_cbc(self, data) -> bytes:
        if isinstance(data, str):
            data = bytes.fromhex(data)
        dec = self._cipher().decryptor()
        raw = dec.update(data) + dec.finalize()
        return self._pkcs7_unpad(raw)

    def decrypt_aes_cbc_nopad(self, data) -> bytes:
        """Decrypt without removing padding (for manual strip)."""
        if isinstance(data, str):
            data = bytes.fromhex(data)
        dec = self._cipher().decryptor()
        return dec.update(data) + dec.finalize()
