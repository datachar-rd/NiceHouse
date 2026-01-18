"""
Data encryption utilities for sensitive information
Implements AES encryption for PII and sensitive data
"""

import base64
import hashlib
import logging
import os
import secrets
from typing import Optional, Union

from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


class DataEncryption:
    """Handles encryption/decryption of sensitive data"""

    def __init__(self, encryption_key: Optional[str] = None):
        """Initialize encryption with key from environment or generate new one"""
        if encryption_key:
            self.key = encryption_key.encode()
        else:
            # Get key from environment or generate
            env_key = os.getenv("ENCRYPTION_KEY")
            if env_key:
                self.key = base64.urlsafe_b64decode(env_key.encode())
            else:
                # Generate new key (should be stored securely in production)
                self.key = Fernet.generate_key()
                logger.warning("Generated new encryption key - store securely!")

        self.fernet = Fernet(self.key)

    def encrypt_string(self, plaintext: str) -> str:
        """Encrypt a string and return base64 encoded result"""
        if not plaintext:
            return plaintext

        try:
            encrypted_bytes = self.fernet.encrypt(plaintext.encode("utf-8"))
            return base64.urlsafe_b64encode(encrypted_bytes).decode("utf-8")
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise

    def decrypt_string(self, encrypted_text: str) -> str:
        """Decrypt a base64 encoded encrypted string"""
        if not encrypted_text:
            return encrypted_text

        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_text.encode("utf-8"))
            decrypted_bytes = self.fernet.decrypt(encrypted_bytes)
            return decrypted_bytes.decode("utf-8")
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise

    def encrypt_dict(self, data: dict, fields_to_encrypt: list) -> dict:
        """Encrypt specific fields in a dictionary"""
        encrypted_data = data.copy()

        for field in fields_to_encrypt:
            if field in encrypted_data and encrypted_data[field]:
                encrypted_data[field] = self.encrypt_string(str(encrypted_data[field]))

        return encrypted_data

    def decrypt_dict(self, data: dict, fields_to_decrypt: list) -> dict:
        """Decrypt specific fields in a dictionary"""
        decrypted_data = data.copy()

        for field in fields_to_decrypt:
            if field in decrypted_data and decrypted_data[field]:
                try:
                    decrypted_data[field] = self.decrypt_string(decrypted_data[field])
                except Exception as e:
                    logger.error(f"Failed to decrypt field {field}: {e}")
                    # Keep original value if decryption fails

        return decrypted_data

    def hash_sensitive_data(self, data: str, salt: Optional[str] = None) -> tuple:
        """Hash sensitive data with salt for secure storage"""
        if not salt:
            salt = secrets.token_hex(16)

        # Use PBKDF2 for secure hashing
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt.encode(),
            iterations=100000,
            backend=default_backend(),
        )

        hashed = base64.urlsafe_b64encode(kdf.derive(data.encode())).decode()
        return hashed, salt

    def verify_hashed_data(self, data: str, hashed_data: str, salt: str) -> bool:
        """Verify data against its hash"""
        try:
            new_hash, _ = self.hash_sensitive_data(data, salt)
            return new_hash == hashed_data
        except Exception as e:
            logger.error(f"Hash verification error: {e}")
            return False


class PIIEncryption:
    """Specialized encryption for Personally Identifiable Information"""

    # Fields that should always be encrypted
    PII_FIELDS = {
        "cedula_number",
        "passport_number",
        "phone_number",
        "whatsapp_number",
        "full_name",
        "address",
        "email",  # In some contexts
        "document_data",
        "extracted_data",
    }

    # Fields that should be hashed (one-way)
    HASH_FIELDS = {"password", "api_key", "secret_token"}

    def __init__(self):
        self.encryptor = DataEncryption()

    def encrypt_user_pii(self, user_data: dict) -> dict:
        """Encrypt PII fields in user data"""
        pii_fields_present = [field for field in self.PII_FIELDS if field in user_data]
        return self.encryptor.encrypt_dict(user_data, pii_fields_present)

    def decrypt_user_pii(self, user_data: dict) -> dict:
        """Decrypt PII fields in user data"""
        pii_fields_present = [field for field in self.PII_FIELDS if field in user_data]
        return self.encryptor.decrypt_dict(user_data, pii_fields_present)

    def encrypt_verification_data(self, verification_data: dict) -> dict:
        """Encrypt sensitive verification data"""
        sensitive_fields = [
            "document_number",
            "extracted_data",
            "document_front_url",
            "document_back_url",
            "selfie_url",
        ]

        fields_present = [
            field for field in sensitive_fields if field in verification_data
        ]
        return self.encryptor.encrypt_dict(verification_data, fields_present)

    def decrypt_verification_data(self, verification_data: dict) -> dict:
        """Decrypt sensitive verification data"""
        sensitive_fields = [
            "document_number",
            "extracted_data",
            "document_front_url",
            "document_back_url",
            "selfie_url",
        ]

        fields_present = [
            field for field in sensitive_fields if field in verification_data
        ]
        return self.encryptor.decrypt_dict(verification_data, fields_present)

    def mask_sensitive_data(
        self, data: str, mask_char: str = "*", visible_chars: int = 4
    ) -> str:
        """Mask sensitive data for display purposes"""
        if not data or len(data) <= visible_chars:
            return mask_char * len(data) if data else ""

        return data[:visible_chars] + mask_char * (len(data) - visible_chars)

    def mask_cedula(self, cedula: str) -> str:
        """Mask Dominican cedula for display"""
        if not cedula:
            return ""

        # Format: XXX-XXXXXXX-X -> XXX-****XXX-X
        if len(cedula) >= 11:
            return f"{cedula[:3]}-****{cedula[-4:]}"
        return self.mask_sensitive_data(cedula, visible_chars=3)

    def mask_phone(self, phone: str) -> str:
        """Mask phone number for display"""
        if not phone:
            return ""

        # Show country code and last 4 digits
        if len(phone) >= 8:
            return f"{phone[:3]}****{phone[-4:]}"
        return self.mask_sensitive_data(phone, visible_chars=2)


# Global instances
data_encryptor = DataEncryption()
pii_encryptor = PIIEncryption()
