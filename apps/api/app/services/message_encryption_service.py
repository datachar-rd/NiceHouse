"""
Message encryption service for sensitive chat data.
Provides end-to-end encryption capabilities for chat messages.
"""

import base64
import hashlib
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from ..config import get_settings
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class EncryptionType:
    """Types of encryption available."""

    SYMMETRIC = "symmetric"  # Fast, for regular messages
    ASYMMETRIC = "asymmetric"  # Secure, for key exchange
    HYBRID = "hybrid"  # Best of both worlds


class MessageEncryptionService:
    """Service for encrypting and decrypting chat messages."""

    def __init__(self):
        self.redis_client: Optional[object] = None

        # Master encryption key (should be from environment in production)
        self.master_key = self._get_or_create_master_key()

        # Key rotation settings
        self.key_rotation_days = 30
        self.max_keys_per_user = 5

        # Encryption settings
        self.symmetric_algorithm = algorithms.AES
        self.key_size = 256  # bits
        self.iv_size = 16  # bytes

        # Cache settings
        self.key_cache_ttl = 3600  # 1 hour

    def _get_or_create_master_key(self) -> bytes:
        """Get or create the master encryption key."""
        # In production, this should come from a secure key management service
        master_key_env = (
            settings.ENCRYPTION_MASTER_KEY
            if hasattr(settings, "ENCRYPTION_MASTER_KEY")
            else None
        )

        if master_key_env:
            return base64.b64decode(master_key_env.encode())

        # Generate a new key (for development only)
        logger.warning(
            "Generating new master key - this should not happen in production!"
        )
        return Fernet.generate_key()

    async def get_redis_client(self):
        """Redis removed: return a no-op client to keep interfaces intact."""
        if self.redis_client is None:

            class _NoopRedis:
                async def hset(self, *args, **kwargs):
                    return 0

                async def expire(self, *args, **kwargs):
                    return True

                async def set(self, *args, **kwargs):
                    return True

                async def get(self, *args, **kwargs):
                    return None

                async def hgetall(self, *args, **kwargs):
                    return {}

            self.redis_client = _NoopRedis()
        return self.redis_client

    async def generate_user_keypair(self, user_id: str) -> Dict[str, str]:
        """
        Generate RSA keypair for a user.

        Args:
            user_id: User ID to generate keys for

        Returns:
            Dict with public and private keys (base64 encoded)
        """
        try:
            # Generate RSA keypair
            private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            public_key = private_key.public_key()

            # Serialize keys
            private_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )

            public_pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )

            # Encode to base64 for storage
            private_key_b64 = base64.b64encode(private_pem).decode()
            public_key_b64 = base64.b64encode(public_pem).decode()

            # Store keys in Redis with expiration
            redis_client = await self.get_redis_client()

            key_data = {
                "private_key": private_key_b64,
                "public_key": public_key_b64,
                "created_at": datetime.utcnow().isoformat(),
                "key_id": self._generate_key_id(user_id),
            }

            await redis_client.hset(
                f"user_keypair:{user_id}",
                mapping={
                    k: v.encode() if isinstance(v, str) else v
                    for k, v in key_data.items()
                },
            )
            await redis_client.expire(
                f"user_keypair:{user_id}", 86400 * self.key_rotation_days
            )

            # Store public key separately for easy access
            await redis_client.set(
                f"public_key:{user_id}",
                public_key_b64.encode(),
                ex=86400 * self.key_rotation_days,
            )

            logger.info(f"Generated new keypair for user {user_id}")

            return {
                "public_key": public_key_b64,
                "private_key": private_key_b64,
                "key_id": key_data["key_id"],
            }

        except Exception as e:
            logger.error(f"Error generating user keypair: {e}")
            raise NiceHouseError(f"Failed to generate encryption keys: {str(e)}")

    async def get_user_public_key(self, user_id: str) -> Optional[str]:
        """
        Get user's public key.

        Args:
            user_id: User ID

        Returns:
            Base64 encoded public key or None if not found
        """
        try:
            redis_client = await self.get_redis_client()

            public_key = await redis_client.get(f"public_key:{user_id}")
            if public_key:
                return public_key.decode()

            # Try to get from full keypair
            keypair = await redis_client.hgetall(f"user_keypair:{user_id}")
            if keypair and b"public_key" in keypair:
                return keypair[b"public_key"].decode()

            return None

        except Exception as e:
            logger.error(f"Error getting user public key: {e}")
            return None

    async def encrypt_message_symmetric(
        self, message: str, conversation_id: str, sender_id: str, recipient_id: str
    ) -> Dict[str, Any]:
        """
        Encrypt message using symmetric encryption.

        Args:
            message: Message to encrypt
            conversation_id: Conversation ID
            sender_id: Sender user ID
            recipient_id: Recipient user ID

        Returns:
            Dict with encrypted data and metadata
        """
        try:
            # Get or create conversation key
            conv_key = await self._get_or_create_conversation_key(conversation_id)

            # Generate random IV
            iv = os.urandom(self.iv_size)

            # Create cipher
            cipher = Cipher(algorithms.AES(conv_key), modes.CBC(iv))
            encryptor = cipher.encryptor()

            # Pad message to block size
            padded_message = self._pad_message(message.encode())

            # Encrypt
            encrypted_data = encryptor.update(padded_message) + encryptor.finalize()

            # Create result
            result = {
                "encrypted_content": base64.b64encode(encrypted_data).decode(),
                "iv": base64.b64encode(iv).decode(),
                "encryption_type": EncryptionType.SYMMETRIC,
                "key_id": self._generate_key_id(conversation_id),
                "encrypted_at": datetime.utcnow().isoformat(),
            }

            logger.debug(f"Message encrypted for conversation {conversation_id}")
            return result

        except Exception as e:
            logger.error(f"Error encrypting message: {e}")
            raise NiceHouseError(f"Failed to encrypt message: {str(e)}")

    async def decrypt_message_symmetric(
        self, encrypted_data: Dict[str, Any], conversation_id: str, user_id: str
    ) -> str:
        """
        Decrypt message using symmetric encryption.

        Args:
            encrypted_data: Encrypted message data
            conversation_id: Conversation ID
            user_id: User ID requesting decryption

        Returns:
            Decrypted message content
        """
        try:
            # Get conversation key
            conv_key = await self._get_conversation_key(conversation_id)
            if not conv_key:
                raise NiceHouseError("Conversation key not found")

            # Extract data
            encrypted_content = base64.b64decode(encrypted_data["encrypted_content"])
            iv = base64.b64decode(encrypted_data["iv"])

            # Create cipher
            cipher = Cipher(algorithms.AES(conv_key), modes.CBC(iv))
            decryptor = cipher.decryptor()

            # Decrypt
            padded_message = decryptor.update(encrypted_content) + decryptor.finalize()

            # Remove padding
            message = self._unpad_message(padded_message)

            logger.debug(
                f"Message decrypted for user {user_id} in conversation {conversation_id}"
            )
            return message.decode()

        except Exception as e:
            logger.error(f"Error decrypting message: {e}")
            raise NiceHouseError(f"Failed to decrypt message: {str(e)}")

    async def encrypt_message_hybrid(
        self, message: str, sender_id: str, recipient_id: str, conversation_id: str
    ) -> Dict[str, Any]:
        """
        Encrypt message using hybrid encryption (RSA + AES).

        Args:
            message: Message to encrypt
            sender_id: Sender user ID
            recipient_id: Recipient user ID
            conversation_id: Conversation ID

        Returns:
            Dict with encrypted data and metadata
        """
        try:
            # Get recipient's public key
            recipient_public_key = await self.get_user_public_key(recipient_id)
            if not recipient_public_key:
                # Fall back to symmetric encryption
                return await self.encrypt_message_symmetric(
                    message, conversation_id, sender_id, recipient_id
                )

            # Generate random AES key for this message
            message_key = os.urandom(32)  # 256-bit key
            iv = os.urandom(self.iv_size)

            # Encrypt message with AES
            cipher = Cipher(algorithms.AES(message_key), modes.CBC(iv))
            encryptor = cipher.encryptor()

            padded_message = self._pad_message(message.encode())
            encrypted_message = encryptor.update(padded_message) + encryptor.finalize()

            # Encrypt AES key with recipient's RSA public key
            public_key = serialization.load_pem_public_key(
                base64.b64decode(recipient_public_key)
            )

            encrypted_key = public_key.encrypt(
                message_key,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None,
                ),
            )

            result = {
                "encrypted_content": base64.b64encode(encrypted_message).decode(),
                "encrypted_key": base64.b64encode(encrypted_key).decode(),
                "iv": base64.b64encode(iv).decode(),
                "encryption_type": EncryptionType.HYBRID,
                "recipient_id": recipient_id,
                "encrypted_at": datetime.utcnow().isoformat(),
            }

            logger.debug(f"Message encrypted with hybrid encryption for {recipient_id}")
            return result

        except Exception as e:
            logger.error(f"Error encrypting message with hybrid encryption: {e}")
            # Fall back to symmetric encryption
            return await self.encrypt_message_symmetric(
                message, conversation_id, sender_id, recipient_id
            )

    async def decrypt_message_hybrid(
        self, encrypted_data: Dict[str, Any], user_id: str
    ) -> str:
        """
        Decrypt message using hybrid encryption.

        Args:
            encrypted_data: Encrypted message data
            user_id: User ID requesting decryption

        Returns:
            Decrypted message content
        """
        try:
            # Get user's private key
            redis_client = await self.get_redis_client()
            keypair = await redis_client.hgetall(f"user_keypair:{user_id}")

            if not keypair or b"private_key" not in keypair:
                raise NiceHouseError("User private key not found")

            private_key_pem = keypair[b"private_key"].decode()
            private_key = serialization.load_pem_private_key(
                base64.b64decode(private_key_pem), password=None
            )

            # Decrypt AES key with RSA private key
            encrypted_key = base64.b64decode(encrypted_data["encrypted_key"])
            message_key = private_key.decrypt(
                encrypted_key,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None,
                ),
            )

            # Decrypt message with AES key
            encrypted_content = base64.b64decode(encrypted_data["encrypted_content"])
            iv = base64.b64decode(encrypted_data["iv"])

            cipher = Cipher(algorithms.AES(message_key), modes.CBC(iv))
            decryptor = cipher.decryptor()

            padded_message = decryptor.update(encrypted_content) + decryptor.finalize()
            message = self._unpad_message(padded_message)

            logger.debug(f"Message decrypted with hybrid encryption for user {user_id}")
            return message.decode()

        except Exception as e:
            logger.error(f"Error decrypting message with hybrid encryption: {e}")
            raise NiceHouseError(f"Failed to decrypt message: {str(e)}")

    async def encrypt_sensitive_data(
        self, data: str, context: str = "general"
    ) -> Dict[str, Any]:
        """
        Encrypt sensitive data using master key.

        Args:
            data: Data to encrypt
            context: Context for the encryption

        Returns:
            Dict with encrypted data
        """
        try:
            # Use Fernet for simple symmetric encryption
            fernet = Fernet(self.master_key)
            encrypted_data = fernet.encrypt(data.encode())

            return {
                "encrypted_data": base64.b64encode(encrypted_data).decode(),
                "encryption_type": "master_key",
                "context": context,
                "encrypted_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error encrypting sensitive data: {e}")
            raise NiceHouseError(f"Failed to encrypt sensitive data: {str(e)}")

    async def decrypt_sensitive_data(self, encrypted_data: Dict[str, Any]) -> str:
        """
        Decrypt sensitive data using master key.

        Args:
            encrypted_data: Encrypted data dict

        Returns:
            Decrypted data
        """
        try:
            fernet = Fernet(self.master_key)
            encrypted_bytes = base64.b64decode(encrypted_data["encrypted_data"])
            decrypted_data = fernet.decrypt(encrypted_bytes)

            return decrypted_data.decode()

        except Exception as e:
            logger.error(f"Error decrypting sensitive data: {e}")
            raise NiceHouseError(f"Failed to decrypt sensitive data: {str(e)}")

    async def _get_or_create_conversation_key(self, conversation_id: str) -> bytes:
        """Get or create encryption key for a conversation."""
        redis_client = await self.get_redis_client()

        # Try to get existing key
        key = await redis_client.get(f"conv_key:{conversation_id}")
        if key:
            return key

        # Generate new key
        new_key = os.urandom(32)  # 256-bit key

        # Store with expiration
        await redis_client.set(
            f"conv_key:{conversation_id}", new_key, ex=86400 * self.key_rotation_days
        )

        logger.info(f"Generated new conversation key for {conversation_id}")
        return new_key

    async def _get_conversation_key(self, conversation_id: str) -> Optional[bytes]:
        """Get conversation encryption key."""
        redis_client = await self.get_redis_client()
        return await redis_client.get(f"conv_key:{conversation_id}")

    def _pad_message(self, message: bytes) -> bytes:
        """Pad message to block size using PKCS7."""
        block_size = 16  # AES block size
        padding_length = block_size - (len(message) % block_size)
        padding = bytes([padding_length] * padding_length)
        return message + padding

    def _unpad_message(self, padded_message: bytes) -> bytes:
        """Remove PKCS7 padding from message."""
        padding_length = padded_message[-1]
        return padded_message[:-padding_length]

    def _generate_key_id(self, identifier: str) -> str:
        """Generate a key ID for tracking."""
        return hashlib.sha256(
            f"{identifier}:{datetime.utcnow().date()}".encode()
        ).hexdigest()[:16]

    async def rotate_conversation_key(self, conversation_id: str) -> bool:
        """
        Rotate encryption key for a conversation.

        Args:
            conversation_id: Conversation ID

        Returns:
            True if successful
        """
        try:
            redis_client = await self.get_redis_client()

            # Archive old key
            old_key = await redis_client.get(f"conv_key:{conversation_id}")
            if old_key:
                await redis_client.set(
                    f"conv_key_archive:{conversation_id}:{datetime.utcnow().isoformat()}",
                    old_key,
                    ex=86400 * 90,  # Keep for 90 days
                )

            # Generate new key
            new_key = os.urandom(32)
            await redis_client.set(
                f"conv_key:{conversation_id}",
                new_key,
                ex=86400 * self.key_rotation_days,
            )

            logger.info(f"Rotated conversation key for {conversation_id}")
            return True

        except Exception as e:
            logger.error(f"Error rotating conversation key: {e}")
            return False

    async def get_encryption_stats(self) -> Dict[str, Any]:
        """Get encryption usage statistics."""
        try:
            redis_client = await self.get_redis_client()

            # Count active keys
            conv_keys = await redis_client.keys("conv_key:*")
            user_keys = await redis_client.keys("user_keypair:*")

            stats = {
                "active_conversation_keys": len(conv_keys),
                "active_user_keypairs": len(user_keys),
                "key_rotation_days": self.key_rotation_days,
                "encryption_algorithm": "AES-256-CBC",
                "key_exchange_algorithm": "RSA-2048",
                "last_updated": datetime.utcnow().isoformat(),
            }

            return stats

        except Exception as e:
            logger.error(f"Error getting encryption stats: {e}")
            return {
                "active_conversation_keys": 0,
                "active_user_keypairs": 0,
                "error": str(e),
            }


# Global instance
message_encryption_service = MessageEncryptionService()
