"""
Tests for chat security and moderation features.
"""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import ChatReport, Conversation, Message, MessageType
from app.models.user import User
from app.services.admin_moderation_service import AdminAction, admin_moderation_service
from app.services.chat_moderation_service import (
    ModerationAction,
    SpamType,
    chat_moderation_service,
)
from app.services.message_encryption_service import (
    EncryptionType,
    message_encryption_service,
)
from app.services.user_blocking_service import (
    BlockReason,
    BlockType,
    user_blocking_service,
)


class TestChatModerationService:
    """Test chat moderation functionality."""

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def sample_user_id(self):
        """Sample user ID for testing."""
        return str(uuid4())

    @pytest.fixture
    def sample_conversation_id(self):
        """Sample conversation ID for testing."""
        return str(uuid4())

    @pytest.mark.asyncio
    async def test_spam_detection_scam_patterns(
        self, mock_db, sample_user_id, sample_conversation_id
    ):
        """Test detection of scam patterns in messages."""

        # Test Dominican scam phrases
        scam_messages = [
            "Envía dinero urgente por favor",
            "Oportunidad única de inversión garantizada",
            "Gana dinero fácil desde casa $500 diarios",
            "Herencia millonaria necesita transferencia",
        ]

        for message in scam_messages:
            result = await chat_moderation_service.moderate_message(
                content=message,
                user_id=sample_user_id,
                conversation_id=sample_conversation_id,
                db=mock_db,
            )

            assert result.action in [ModerationAction.QUARANTINE, ModerationAction.FLAG]
            assert SpamType.SCAM_PATTERNS in result.spam_types
            assert result.confidence > 0.5

    @pytest.mark.asyncio
    async def test_contact_spam_detection(
        self, mock_db, sample_user_id, sample_conversation_id
    ):
        """Test detection of contact information spam."""

        spam_message = "Llama al 809-555-1234 o escríbeme al telegram @spammer whatsapp +1-555-123-4567"

        result = await chat_moderation_service.moderate_message(
            content=spam_message,
            user_id=sample_user_id,
            conversation_id=sample_conversation_id,
            db=mock_db,
        )

        assert result.action != ModerationAction.ALLOW
        assert SpamType.FAKE_CONTACT_INFO in result.spam_types
        assert "Multiple contact methods shared" in result.reasons

    @pytest.mark.asyncio
    async def test_inappropriate_content_detection(
        self, mock_db, sample_user_id, sample_conversation_id
    ):
        """Test detection of inappropriate content."""

        inappropriate_messages = [
            "Vendo drogas baratas",
            "Tengo armas para vender",
            "Contenido sexual explícito xxx",
        ]

        for message in inappropriate_messages:
            result = await chat_moderation_service.moderate_message(
                content=message,
                user_id=sample_user_id,
                conversation_id=sample_conversation_id,
                db=mock_db,
            )

            assert result.action == ModerationAction.QUARANTINE
            assert SpamType.INAPPROPRIATE_CONTENT in result.spam_types
            assert result.confidence > 0.8

    @pytest.mark.asyncio
    async def test_rate_limiting(self, sample_user_id, sample_conversation_id):
        """Test rate limiting functionality."""

        # Mock Redis client
        with patch.object(chat_moderation_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client

            # Simulate rate limit exceeded
            mock_client.incr.return_value = 15  # Above limit of 10
            mock_client.expire.return_value = True

            result = await chat_moderation_service.check_rate_limits(
                sample_user_id, sample_conversation_id
            )

            assert result["exceeded"] is True
            assert result["type"] == "messages_per_minute"

    @pytest.mark.asyncio
    async def test_repetitive_content_detection(
        self, sample_user_id, sample_conversation_id
    ):
        """Test detection of repetitive content."""

        with patch.object(chat_moderation_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client

            # Simulate identical message count above threshold
            mock_client.hincrby.return_value = 5  # Above limit of 3
            mock_client.expire.return_value = True
            mock_client.lrange.return_value = []
            mock_client.lpush.return_value = True
            mock_client.ltrim.return_value = True

            result = await chat_moderation_service.check_repetitive_content(
                "Same message repeated", sample_user_id, sample_conversation_id
            )

            assert result["is_repetitive"] is True
            assert result["type"] == "identical_content"

    @pytest.mark.asyncio
    async def test_file_moderation(
        self, mock_db, sample_user_id, sample_conversation_id
    ):
        """Test file upload moderation."""

        # Test suspicious file
        suspicious_metadata = {
            "file_info": {
                "mime_type": "application/octet-stream",
                "file_size": 15 * 1024 * 1024,  # 15MB - above limit
                "filename": "virus.exe",
            }
        }

        result = await chat_moderation_service.moderate_message(
            content="File upload",
            user_id=sample_user_id,
            conversation_id=sample_conversation_id,
            message_type=MessageType.FILE,
            metadata=suspicious_metadata,
            db=mock_db,
        )

        assert result.action == ModerationAction.BLOCK
        assert "File size exceeds limit" in result.reasons


class TestUserBlockingService:
    """Test user blocking functionality."""

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def sample_user_ids(self):
        """Sample user IDs for testing."""
        return {"blocker": uuid4(), "blocked": uuid4(), "conversation": uuid4()}

    @pytest.mark.asyncio
    async def test_block_user_in_conversation(self, mock_db, sample_user_ids):
        """Test blocking a user in a specific conversation."""

        # Mock conversation lookup
        mock_conversation = AsyncMock()
        mock_conversation.id = sample_user_ids["conversation"]
        mock_conversation.participant_1_id = sample_user_ids["blocker"]
        mock_conversation.participant_2_id = sample_user_ids["blocked"]
        mock_conversation.is_deleted = False

        mock_result = AsyncMock()
        mock_result.scalar_one_or_none.return_value = mock_conversation
        mock_db.execute.return_value = mock_result
        mock_db.commit.return_value = None

        # Mock Redis client
        with patch.object(user_blocking_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.hset.return_value = True
            mock_client.expire.return_value = True
            mock_client.sadd.return_value = True
            mock_client.hincrby.return_value = 1

            result = await user_blocking_service.block_user_in_conversation(
                blocker_id=sample_user_ids["blocker"],
                blocked_id=sample_user_ids["blocked"],
                conversation_id=sample_user_ids["conversation"],
                reason=BlockReason.SPAM,
                notes="Test block",
                db=mock_db,
            )

            assert result["success"] is True
            assert result["blocked_user_id"] == str(sample_user_ids["blocked"])
            assert result["reason"] == BlockReason.SPAM.value

    @pytest.mark.asyncio
    async def test_global_user_block(self, mock_db, sample_user_ids):
        """Test globally blocking a user."""

        # Mock users lookup
        mock_users = [AsyncMock(), AsyncMock()]
        mock_result = AsyncMock()
        mock_result.scalars.return_value.all.return_value = mock_users
        mock_db.execute.return_value = mock_result
        mock_db.commit.return_value = None

        # Mock Redis client
        with patch.object(user_blocking_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.hset.return_value = True
            mock_client.expire.return_value = True
            mock_client.sadd.return_value = True
            mock_client.hincrby.return_value = 1

            result = await user_blocking_service.block_user_globally(
                blocker_id=sample_user_ids["blocker"],
                blocked_id=sample_user_ids["blocked"],
                reason=BlockReason.HARASSMENT,
                duration_type="temporary",
                notes="Test global block",
                db=mock_db,
            )

            assert result["success"] is True
            assert result["blocked_user_id"] == str(sample_user_ids["blocked"])
            assert result["duration_type"] == "temporary"
            assert result["expires_at"] is not None

    @pytest.mark.asyncio
    async def test_is_user_blocked(self, sample_user_ids):
        """Test checking if a user is blocked."""

        with patch.object(user_blocking_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client

            # Mock global block exists
            mock_client.hgetall.return_value = {
                "blocker_id": str(sample_user_ids["blocker"]),
                "blocked_id": str(sample_user_ids["blocked"]),
                "reason": "spam",
                "blocked_at": datetime.utcnow().isoformat(),
                "expires_at": "",
            }

            result = await user_blocking_service.is_user_blocked(
                sample_user_ids["blocker"], sample_user_ids["blocked"]
            )

            assert result["is_blocked"] is True
            assert result["block_type"] == "global"
            assert result["reason"] == "spam"

    @pytest.mark.asyncio
    async def test_auto_block_conditions(self, mock_db, sample_user_ids):
        """Test auto-block condition checking."""

        # Mock database queries
        mock_result = AsyncMock()
        mock_result.scalar.return_value = 6  # Above threshold
        mock_db.execute.return_value = mock_result

        # Mock Redis client
        with patch.object(user_blocking_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.get.return_value = "25"  # Above spam threshold

            result = await user_blocking_service.check_auto_block_conditions(
                sample_user_ids["blocked"], db=mock_db
            )

            assert result["should_auto_block"] is True
            assert len(result["reasons"]) > 0
            assert result["recommended_duration"] == "temporary"


class TestMessageEncryption:
    """Test message encryption functionality."""

    @pytest.fixture
    def sample_user_id(self):
        """Sample user ID for testing."""
        return str(uuid4())

    @pytest.fixture
    def sample_conversation_id(self):
        """Sample conversation ID for testing."""
        return str(uuid4())

    @pytest.mark.asyncio
    async def test_generate_user_keypair(self, sample_user_id):
        """Test RSA keypair generation for users."""

        with patch.object(message_encryption_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.hset.return_value = True
            mock_client.expire.return_value = True
            mock_client.set.return_value = True

            result = await message_encryption_service.generate_user_keypair(
                sample_user_id
            )

            assert "public_key" in result
            assert "private_key" in result
            assert "key_id" in result
            assert result["public_key"].startswith(
                "LS0tLS1CRUdJTi"
            )  # Base64 PEM header

    @pytest.mark.asyncio
    async def test_symmetric_encryption(self, sample_user_id, sample_conversation_id):
        """Test symmetric message encryption."""

        message = "This is a test message with sensitive data: 809-555-1234"

        with patch.object(message_encryption_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.get.return_value = b"test_key_32_bytes_long_for_aes256"
            mock_client.set.return_value = True
            mock_client.expire.return_value = True

            # Test encryption
            encrypted_result = (
                await message_encryption_service.encrypt_message_symmetric(
                    message=message,
                    conversation_id=sample_conversation_id,
                    sender_id=sample_user_id,
                    recipient_id=str(uuid4()),
                )
            )

            assert encrypted_result["encryption_type"] == EncryptionType.SYMMETRIC
            assert "encrypted_content" in encrypted_result
            assert "iv" in encrypted_result
            assert encrypted_result["encrypted_content"] != message

            # Test decryption
            decrypted_message = (
                await message_encryption_service.decrypt_message_symmetric(
                    encrypted_data=encrypted_result,
                    conversation_id=sample_conversation_id,
                    user_id=sample_user_id,
                )
            )

            assert decrypted_message == message

    @pytest.mark.asyncio
    async def test_sensitive_data_detection(self):
        """Test detection of sensitive information in messages."""

        from app.routers.chat import _should_encrypt_message

        # Test messages with sensitive data
        sensitive_messages = [
            "Mi número es 809-555-1234",
            "Email: test@example.com",
            "Cédula: 001-1234567-8",
            "Password: myyour-password",
            "PIN: 1234",
        ]

        for message in sensitive_messages:
            should_encrypt = await _should_encrypt_message(message)
            assert should_encrypt is True

        # Test normal messages
        normal_messages = [
            "Hola, ¿cómo estás?",
            "La propiedad está disponible",
            "Podemos reunirnos mañana",
        ]

        for message in normal_messages:
            should_encrypt = await _should_encrypt_message(message)
            assert should_encrypt is False

    @pytest.mark.asyncio
    async def test_hybrid_encryption_fallback(
        self, sample_user_id, sample_conversation_id
    ):
        """Test hybrid encryption with fallback to symmetric."""

        message = "Test message for hybrid encryption"
        recipient_id = str(uuid4())

        with patch.object(message_encryption_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client

            # Mock no public key available (should fallback to symmetric)
            with patch.object(
                message_encryption_service, "get_user_public_key"
            ) as mock_get_key:
                mock_get_key.return_value = None

                # Mock symmetric encryption components
                mock_client.get.return_value = b"test_key_32_bytes_long_for_aes256"
                mock_client.set.return_value = True
                mock_client.expire.return_value = True

                result = await message_encryption_service.encrypt_message_hybrid(
                    message=message,
                    sender_id=sample_user_id,
                    recipient_id=recipient_id,
                    conversation_id=sample_conversation_id,
                )

                # Should fallback to symmetric encryption
                assert result["encryption_type"] == EncryptionType.SYMMETRIC


class TestAdminModerationService:
    """Test admin moderation functionality."""

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def sample_ids(self):
        """Sample IDs for testing."""
        return {
            "admin": uuid4(),
            "report": uuid4(),
            "user": uuid4(),
            "message": uuid4(),
        }

    @pytest.mark.asyncio
    async def test_process_report_delete_message(self, mock_db, sample_ids):
        """Test processing a report with delete message action."""

        # Mock report lookup
        mock_report = AsyncMock()
        mock_report.id = sample_ids["report"]
        mock_report.reported_user_id = sample_ids["user"]
        mock_report.message = AsyncMock()
        mock_report.message.id = sample_ids["message"]

        mock_result = AsyncMock()
        mock_result.scalar_one_or_none.return_value = mock_report
        mock_db.execute.return_value = mock_result
        mock_db.commit.return_value = None

        # Mock Redis client
        with patch.object(admin_moderation_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.lpush.return_value = True
            mock_client.ltrim.return_value = True
            mock_client.hincrby.return_value = 1

            result = await admin_moderation_service.process_report(
                report_id=sample_ids["report"],
                admin_id=sample_ids["admin"],
                action=AdminAction.DELETE_MESSAGE,
                notes="Inappropriate content",
                db=mock_db,
            )

            assert result["success"] is True
            assert result["action"] == AdminAction.DELETE_MESSAGE.value
            assert len(result["action_results"]) > 0

    @pytest.mark.asyncio
    async def test_user_suspension(self, mock_db, sample_ids):
        """Test user suspension functionality."""

        with patch.object(admin_moderation_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            mock_client.hset.return_value = True
            mock_client.hincrby.return_value = 1

            result = await admin_moderation_service.suspend_user(
                user_id=sample_ids["user"],
                admin_id=sample_ids["admin"],
                duration_type="medium",
                reason="Multiple spam reports",
                db=mock_db,
            )

            assert result["success"] is True
            assert result["action"] == "suspended"
            assert result["duration_type"] == "medium"
            assert result["expires_at"] is not None

    @pytest.mark.asyncio
    async def test_get_moderation_stats(self):
        """Test getting moderation statistics."""

        with patch.object(admin_moderation_service, "get_redis_client") as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client

            # Mock stats data
            mock_client.hgetall.return_value = {
                "admin:123:reports_processed": "15",
                "action:delete_message": "8",
                "action:warn_user": "5",
                "action:suspend_user": "2",
            }

            stats = await admin_moderation_service.get_moderation_dashboard_stats(
                days=30
            )

            assert "reports" in stats
            assert "actions" in stats
            assert "top_admins" in stats
            assert stats["period_days"] == 30


class TestChatSecurityIntegration:
    """Integration tests for chat security features."""

    @pytest.mark.asyncio
    async def test_message_send_with_moderation(self, client: TestClient, auth_headers):
        """Test sending a message with moderation checks."""

        # This would require a full integration test setup
        # with database, Redis, and authentication
        pass

    @pytest.mark.asyncio
    async def test_report_and_admin_action_flow(self, client: TestClient, auth_headers):
        """Test the complete flow from report to admin action."""

        # This would test:
        # 1. User reports inappropriate message
        # 2. Admin reviews report
        # 3. Admin takes action (delete, warn, suspend)
        # 4. User receives notification of action
        pass

    @pytest.mark.asyncio
    async def test_encryption_end_to_end(self, client: TestClient, auth_headers):
        """Test end-to-end message encryption."""

        # This would test:
        # 1. User sends message with sensitive data
        # 2. Message is automatically encrypted
        # 3. Recipient can decrypt and read message
        # 4. Message is stored encrypted in database
        pass


# Performance and stress tests
class TestChatSecurityPerformance:
    """Performance tests for chat security features."""

    @pytest.mark.asyncio
    async def test_moderation_performance(self):
        """Test moderation performance with high message volume."""

        # Test moderating 1000 messages in reasonable time
        messages = [f"Test message {i}" for i in range(1000)]

        start_time = datetime.utcnow()

        tasks = []
        for i, message in enumerate(messages):
            task = chat_moderation_service.moderate_message(
                content=message,
                user_id=str(uuid4()),
                conversation_id=str(uuid4()),
                db=AsyncMock(),
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks)

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        # Should process 1000 messages in under 10 seconds
        assert duration < 10.0
        assert len(results) == 1000
        assert all(isinstance(r.action, ModerationAction) for r in results)

    @pytest.mark.asyncio
    async def test_encryption_performance(self):
        """Test encryption performance with various message sizes."""

        # Test messages of different sizes
        message_sizes = [100, 1000, 5000, 10000]  # characters

        for size in message_sizes:
            message = "A" * size

            start_time = datetime.utcnow()

            encrypted = await message_encryption_service.encrypt_message_symmetric(
                message=message,
                conversation_id=str(uuid4()),
                sender_id=str(uuid4()),
                recipient_id=str(uuid4()),
            )

            decrypted = await message_encryption_service.decrypt_message_symmetric(
                encrypted_data=encrypted,
                conversation_id=str(uuid4()),
                user_id=str(uuid4()),
            )

            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()

            # Encryption/decryption should be fast even for large messages
            assert duration < 1.0  # Under 1 second
            assert decrypted == message
