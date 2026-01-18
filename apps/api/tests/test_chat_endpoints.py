"""
Tests for chat API endpoints.
"""

from datetime import datetime
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app
from app.models.chat import Conversation, ConversationParticipant, Message
from app.models.user import User


@pytest.fixture
def test_user():
    return User(
        id="test-user-id",
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        is_verified=True,
        is_active=True,
    )


@pytest.fixture
def test_conversation(test_user):
    return Conversation(
        id="test-conv-id",
        type="direct",
        title="Test Conversation",
        created_by=test_user.id,
        is_active=True,
    )


@pytest.fixture
def authenticated_client():
    """Client with mocked authentication"""
    client = TestClient(app)

    # Mock the authentication dependency
    def mock_get_current_user():
        return User(
            id="test-user-id",
            email="test@example.com",
            username="testuser",
            full_name="Test User",
            is_verified=True,
            is_active=True,
        )

    app.dependency_overrides[get_current_user] = mock_get_current_user

    yield client

    # Clean up
    app.dependency_overrides.clear()


class TestChatEndpoints:

    def test_create_conversation_success(self, authenticated_client):
        """Test successful conversation creation"""
        conversation_data = {
            "type": "direct",
            "title": "New Chat",
            "participants": ["other-user-id"],
        }

        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock database operations
            mock_session.add.return_value = None
            mock_session.commit.return_value = None
            mock_session.refresh.return_value = None

            response = authenticated_client.post(
                "/api/v1/chat/conversations", json=conversation_data
            )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "conversation" in data

    def test_create_conversation_validation_error(self, authenticated_client):
        """Test conversation creation with invalid data"""
        invalid_data = {
            "type": "invalid_type",  # Invalid conversation type
            "participants": [],  # Empty participants
        }

        response = authenticated_client.post(
            "/api/v1/chat/conversations", json=invalid_data
        )

        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        assert "errors" in data

    def test_get_conversations_success(self, authenticated_client):
        """Test getting user conversations"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock query results
            mock_session.query.return_value.join.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = (
                []
            )

            response = authenticated_client.get("/api/v1/chat/conversations")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "conversations" in data
        assert "pagination" in data

    def test_send_message_success(self, authenticated_client):
        """Test successful message sending"""
        message_data = {
            "content": "Hello, this is a test message",
            "message_type": "text",
        }

        with (
            patch("app.routers.chat.get_db") as mock_db,
            patch("app.routers.chat.broadcast_to_conversation") as mock_broadcast,
        ):

            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_conversation.id = "test-conv-id"
            mock_conversation.is_active = True
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_conversation
            )

            # Mock participant exists
            mock_participant = Mock(spec=ConversationParticipant)
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_participant
            )

            response = authenticated_client.post(
                "/api/v1/chat/conversations/test-conv-id/messages", json=message_data
            )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "message" in data

        # Verify WebSocket broadcast was called
        mock_broadcast.assert_called_once()

    def test_send_message_to_nonexistent_conversation(self, authenticated_client):
        """Test sending message to conversation that doesn't exist"""
        message_data = {
            "content": "Hello, this is a test message",
            "message_type": "text",
        }

        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation not found
            mock_session.query.return_value.filter.return_value.first.return_value = (
                None
            )

            response = authenticated_client.post(
                "/api/v1/chat/conversations/nonexistent-id/messages", json=message_data
            )

        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()

    def test_upload_file_success(self, authenticated_client):
        """Test successful file upload"""
        # Create a test file
        test_file_content = b"test file content"

        with (
            patch("app.routers.chat.get_db") as mock_db,
            patch("app.routers.chat.upload_file_to_s3") as mock_upload,
            patch("app.routers.chat.broadcast_to_conversation") as mock_broadcast,
        ):

            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_conversation.id = "test-conv-id"
            mock_conversation.is_active = True
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_conversation
            )

            # Mock S3 upload
            mock_upload.return_value = {
                "file_url": "https://s3.amazonaws.com/bucket/file.txt",
                "file_size": len(test_file_content),
            }

            response = authenticated_client.post(
                "/api/v1/chat/conversations/test-conv-id/upload",
                files={"file": ("test.txt", test_file_content, "text/plain")},
            )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "message" in data

        # Verify S3 upload was called
        mock_upload.assert_called_once()
        mock_broadcast.assert_called_once()

    def test_archive_conversation_success(self, authenticated_client):
        """Test successful conversation archiving"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_conversation.id = "test-conv-id"
            mock_conversation.is_active = True
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_conversation
            )

            response = authenticated_client.patch(
                "/api/v1/chat/conversations/test-conv-id/archive"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert mock_conversation.is_active is False

    def test_block_conversation_success(self, authenticated_client):
        """Test successful conversation blocking"""
        block_data = {"reason": "spam"}

        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_conversation.id = "test-conv-id"
            mock_conversation.is_active = True
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_conversation
            )

            response = authenticated_client.post(
                "/api/v1/chat/conversations/test-conv-id/block", json=block_data
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert mock_conversation.is_blocked is True

    def test_report_message_success(self, authenticated_client):
        """Test successful message reporting"""
        report_data = {
            "reason": "inappropriate_content",
            "details": "Contains offensive language",
        }

        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock message exists
            mock_message = Mock(spec=Message)
            mock_message.id = "test-message-id"
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_message
            )

            response = authenticated_client.post(
                "/api/v1/chat/messages/test-message-id/report", json=report_data
            )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "report" in data

    def test_unauthorized_access(self):
        """Test access without authentication"""
        client = TestClient(app)

        response = client.get("/api/v1/chat/conversations")

        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False


@pytest.mark.asyncio
class TestWebSocketIntegration:
    """Test WebSocket-related chat functionality"""

    async def test_message_broadcast(self):
        """Test that messages are broadcasted via WebSocket"""
        from app.websocket import broadcast_to_conversation

        message_data = {
            "id": "test-message-id",
            "conversation_id": "test-conv-id",
            "sender_id": "test-user-id",
            "content": "Test message",
            "message_type": "text",
            "created_at": "2025-08-30T12:00:00Z",
        }

        with patch("app.websocket.sio.emit") as mock_emit:
            await broadcast_to_conversation("test-conv-id", "new_message", message_data)

            mock_emit.assert_called_once_with(
                "new_message", message_data, room="conversation_test-conv-id"
            )

    async def test_typing_indicators(self):
        """Test typing start/stop indicators"""
        from app.websocket import handle_typing_start, handle_typing_stop

        mock_user = {"id": "test-user-id", "username": "testuser"}
        typing_data = {"conversation_id": "test-conv-id"}

        with patch("app.websocket.sio.emit") as mock_emit:
            await handle_typing_start(mock_user, typing_data)

            mock_emit.assert_called_with(
                "user_typing_start",
                {"user_id": "test-user-id", "conversation_id": "test-conv-id"},
                room="conversation_test-conv-id",
            )

    async def test_join_conversation_room(self):
        """Test joining conversation WebSocket room"""
        from app.websocket import handle_join_conversation

        mock_user = {"id": "test-user-id", "username": "testuser"}
        join_data = {"conversation_id": "test-conv-id"}

        with (
            patch("app.websocket.sio.enter_room") as mock_enter_room,
            patch("app.websocket.sio.emit") as mock_emit,
        ):

            await handle_join_conversation("test-sid", mock_user, join_data)

            mock_enter_room.assert_called_once_with(
                "test-sid", "conversation_test-conv-id"
            )

            mock_emit.assert_called_once_with(
                "joined_conversation",
                {"conversation_id": "test-conv-id"},
                room="test-sid",
            )


class TestAdvancedChatFeatures:
    """Test advanced chat filtering and search features"""

    def test_get_conversations_with_filters(self, authenticated_client):
        """Test getting conversations with advanced filters"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock query results
            mock_session.execute.return_value.scalars.return_value.all.return_value = []
            mock_session.execute.return_value.scalar.return_value = 0

            response = authenticated_client.get(
                "/api/v1/chat/conversations",
                params={
                    "has_unread": True,
                    "property_id": "test-property-id",
                    "created_after": "2025-01-01T00:00:00Z",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "conversations" in data

    def test_get_messages_with_filters(self, authenticated_client):
        """Test getting messages with advanced filters"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_session.execute.return_value.scalar_one_or_none.return_value = (
                mock_conversation
            )

            # Mock messages query
            mock_session.execute.return_value.scalars.return_value.all.return_value = []
            mock_session.execute.return_value.scalar.return_value = 0

            response = authenticated_client.get(
                "/api/v1/chat/conversations/test-conv-id/messages",
                params={
                    "message_type": "text",
                    "is_read": False,
                    "created_after": "2025-01-01T00:00:00Z",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "messages" in data

    def test_advanced_message_search(self, authenticated_client):
        """Test advanced message search with multiple criteria"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock search results
            mock_session.execute.return_value.scalars.return_value.all.return_value = []
            mock_session.execute.return_value.scalar.return_value = 0

            response = authenticated_client.get(
                "/api/v1/chat/search",
                params={
                    "query": "test search",
                    "message_type": "text",
                    "property_id": "test-property-id",
                    "created_after": "2025-01-01T00:00:00Z",
                    "is_read": False,
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "messages" in data

    def test_conversation_stats(self, authenticated_client):
        """Test getting conversation statistics"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_session.execute.return_value.scalar_one_or_none.return_value = (
                mock_conversation
            )

            # Mock stats query
            mock_stats = Mock()
            mock_stats.total_messages = 10
            mock_stats.text_messages = 8
            mock_stats.image_messages = 2
            mock_stats.file_messages = 0
            mock_stats.my_messages = 5
            mock_stats.unread_messages = 2
            mock_stats.first_message_at = datetime(2025, 1, 1)
            mock_stats.last_message_at = datetime(2025, 1, 2)

            mock_session.execute.return_value.first.return_value = mock_stats

            response = authenticated_client.get(
                "/api/v1/chat/conversations/test-conv-id/stats"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "stats" in data
        assert data["stats"]["total_messages"] == 10
        assert data["stats"]["text_messages"] == 8

    def test_bulk_mark_messages_read(self, authenticated_client):
        """Test bulk marking messages as read"""
        message_ids = ["msg-1", "msg-2", "msg-3"]

        with (
            patch("app.routers.chat.get_db") as mock_db,
            patch("app.routers.chat.broadcast_to_conversation") as mock_broadcast,
        ):

            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation exists
            mock_conversation = Mock(spec=Conversation)
            mock_session.execute.return_value.scalar_one_or_none.return_value = (
                mock_conversation
            )

            response = authenticated_client.post(
                "/api/v1/chat/conversations/test-conv-id/messages/bulk-read",
                json=message_ids,
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "3 messages" in data["message"]

        # Verify WebSocket broadcast was called
        mock_broadcast.assert_called_once()

    def test_user_chat_analytics(self, authenticated_client):
        """Test getting user chat analytics"""
        with patch("app.routers.chat.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock conversation stats
            mock_conv_stats = Mock()
            mock_conv_stats.total_conversations = 5
            mock_conv_stats.active_conversations = 3
            mock_conv_stats.new_conversations = 2

            # Mock message stats
            mock_msg_stats = Mock()
            mock_msg_stats.total_messages = 50
            mock_msg_stats.sent_messages = 25
            mock_msg_stats.received_messages = 25
            mock_msg_stats.recent_messages = 10

            mock_session.execute.return_value.first.side_effect = [
                mock_conv_stats,
                mock_msg_stats,
            ]

            response = authenticated_client.get(
                "/api/v1/chat/analytics/chat-summary", params={"days": 30}
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "analytics" in data
        assert data["analytics"]["conversations"]["total"] == 5
        assert data["analytics"]["messages"]["total"] == 50
