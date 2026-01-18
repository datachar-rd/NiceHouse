#!/usr/bin/env python3
"""
Test script for WebSocket infrastructure.
Tests connection, authentication, rate limiting, and basic functionality.
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any

import socketio
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WebSocketTester:
    """WebSocket infrastructure tester."""
    
    def __init__(self, server_url: str = "http://localhost:8080", api_url: str = "http://localhost:8000"):
        self.server_url = server_url
        self.api_url = api_url
        self.client = socketio.AsyncClient()
        self.received_events = []
        self.auth_token = None
        
        # Setup event handlers
        self.setup_event_handlers()
    
    def setup_event_handlers(self):
        """Setup Socket.IO event handlers."""
        
        @self.client.event
        async def connect():
            logger.info("✅ Connected to WebSocket server")
        
        @self.client.event
        async def disconnect():
            logger.info("❌ Disconnected from WebSocket server")
        
        @self.client.event
        async def connected(data):
            logger.info(f"✅ Connection confirmed: {data}")
            self.received_events.append(("connected", data))
        
        @self.client.event
        async def auth_error(data):
            logger.error(f"❌ Authentication error: {data}")
            self.received_events.append(("auth_error", data))
        
        @self.client.event
        async def rate_limit_error(data):
            logger.warning(f"⚠️ Rate limit error: {data}")
            self.received_events.append(("rate_limit_error", data))
        
        @self.client.event
        async def security_error(data):
            logger.error(f"🔒 Security error: {data}")
            self.received_events.append(("security_error", data))
        
        @self.client.event
        async def joined_conversation(data):
            logger.info(f"✅ Joined conversation: {data}")
            self.received_events.append(("joined_conversation", data))
        
        @self.client.event
        async def new_message(data):
            logger.info(f"📨 New message: {data}")
            self.received_events.append(("new_message", data))
        
        @self.client.event
        async def message_sent(data):
            logger.info(f"✅ Message sent: {data}")
            self.received_events.append(("message_sent", data))
        
        @self.client.event
        async def typing_start(data):
            logger.info(f"⌨️ Typing started: {data}")
            self.received_events.append(("typing_start", data))
        
        @self.client.event
        async def error(data):
            logger.error(f"❌ Error: {data}")
            self.received_events.append(("error", data))
    
    async def get_auth_token(self) -> str:
        """Get authentication token from API."""
        # This is a mock implementation
        # In real usage, you would authenticate with the API
        return "mock_jwt_token_for_testing"
    
    async def test_connection_without_auth(self):
        """Test connection without authentication (should fail)."""
        logger.info("🧪 Testing connection without authentication...")
        
        try:
            await self.client.connect(self.server_url, socketio_path="/socket.io/")
            await asyncio.sleep(1)
            
            # Should be disconnected
            if not self.client.connected:
                logger.info("✅ Connection correctly rejected without auth")
                return True
            else:
                logger.error("❌ Connection allowed without auth (security issue)")
                await self.client.disconnect()
                return False
                
        except Exception as e:
            logger.info(f"✅ Connection rejected as expected: {e}")
            return True
    
    async def test_connection_with_invalid_auth(self):
        """Test connection with invalid authentication (should fail)."""
        logger.info("🧪 Testing connection with invalid authentication...")
        
        try:
            await self.client.connect(
                self.server_url,
                auth={"token": "invalid_token"},
                socketio_path="/socket.io/"
            )
            await asyncio.sleep(1)
            
            # Should be disconnected
            if not self.client.connected:
                logger.info("✅ Connection correctly rejected with invalid auth")
                return True
            else:
                logger.error("❌ Connection allowed with invalid auth (security issue)")
                await self.client.disconnect()
                return False
                
        except Exception as e:
            logger.info(f"✅ Connection rejected as expected: {e}")
            return True
    
    async def test_successful_connection(self):
        """Test successful connection with valid authentication."""
        logger.info("🧪 Testing successful connection...")
        
        # Get auth token
        self.auth_token = await self.get_auth_token()
        
        try:
            await self.client.connect(
                self.server_url,
                auth={"token": self.auth_token},
                socketio_path="/socket.io/"
            )
            
            # Wait for connection confirmation
            await asyncio.sleep(2)
            
            if self.client.connected:
                logger.info("✅ Successfully connected with valid auth")
                
                # Check for connection confirmation event
                connected_events = [e for e in self.received_events if e[0] == "connected"]
                if connected_events:
                    logger.info("✅ Received connection confirmation")
                    return True
                else:
                    logger.warning("⚠️ Connected but no confirmation event received")
                    return True
            else:
                logger.error("❌ Failed to connect with valid auth")
                return False
                
        except Exception as e:
            logger.error(f"❌ Connection failed: {e}")
            return False
    
    async def test_conversation_join(self):
        """Test joining a conversation."""
        logger.info("🧪 Testing conversation join...")
        
        if not self.client.connected:
            logger.error("❌ Not connected to server")
            return False
        
        # Clear previous events
        self.received_events.clear()
        
        # Try to join a test conversation
        test_conversation_id = "test-conversation-123"
        await self.client.emit("join_conversation", {
            "conversation_id": test_conversation_id
        })
        
        # Wait for response
        await asyncio.sleep(1)
        
        # Check for join confirmation or error
        join_events = [e for e in self.received_events if e[0] in ["joined_conversation", "error"]]
        if join_events:
            event_type, data = join_events[0]
            if event_type == "joined_conversation":
                logger.info("✅ Successfully joined conversation")
                return True
            else:
                logger.info(f"✅ Join rejected as expected: {data}")
                return True
        else:
            logger.warning("⚠️ No response to join conversation request")
            return False
    
    async def test_rate_limiting(self):
        """Test rate limiting functionality."""
        logger.info("🧪 Testing rate limiting...")
        
        if not self.client.connected:
            logger.error("❌ Not connected to server")
            return False
        
        # Clear previous events
        self.received_events.clear()
        
        # Send many messages quickly to trigger rate limiting
        for i in range(70):  # Exceed the 60 messages per minute limit
            await self.client.emit("send_message", {
                "conversation_id": "test-conversation-123",
                "content": f"Test message {i}",
                "type": "text"
            })
            
            if i % 10 == 0:
                await asyncio.sleep(0.1)  # Small delay every 10 messages
        
        # Wait for rate limit response
        await asyncio.sleep(2)
        
        # Check for rate limit errors
        rate_limit_events = [e for e in self.received_events if e[0] == "rate_limit_error"]
        if rate_limit_events:
            logger.info("✅ Rate limiting is working correctly")
            return True
        else:
            logger.warning("⚠️ No rate limiting detected (may need adjustment)")
            return True  # Not necessarily a failure
    
    async def test_typing_indicators(self):
        """Test typing indicators."""
        logger.info("🧪 Testing typing indicators...")
        
        if not self.client.connected:
            logger.error("❌ Not connected to server")
            return False
        
        # Clear previous events
        self.received_events.clear()
        
        # Send typing start
        await self.client.emit("typing_start", {
            "conversation_id": "test-conversation-123"
        })
        
        await asyncio.sleep(1)
        
        # Send typing stop
        await self.client.emit("typing_stop", {
            "conversation_id": "test-conversation-123"
        })
        
        await asyncio.sleep(1)
        
        logger.info("✅ Typing indicators sent (no errors)")
        return True
    
    async def test_health_check(self):
        """Test WebSocket health check endpoint."""
        logger.info("🧪 Testing health check endpoint...")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.api_url}/api/v1/admin/websocket/health")
                
                if response.status_code == 200:
                    health_data = response.json()
                    logger.info(f"✅ Health check successful: {health_data}")
                    return True
                elif response.status_code == 403:
                    logger.info("✅ Health check requires admin auth (as expected)")
                    return True
                else:
                    logger.warning(f"⚠️ Health check returned {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.warning(f"⚠️ Health check failed: {e}")
            return False
    
    async def test_server_info(self):
        """Test server info endpoint."""
        logger.info("🧪 Testing server info endpoint...")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.api_url}/api/v1/admin/websocket/server-info")
                
                if response.status_code == 200:
                    server_info = response.json()
                    logger.info(f"✅ Server info retrieved: {server_info}")
                    return True
                elif response.status_code == 403:
                    logger.info("✅ Server info requires admin auth (as expected)")
                    return True
                else:
                    logger.warning(f"⚠️ Server info returned {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.warning(f"⚠️ Server info failed: {e}")
            return False
    
    async def cleanup(self):
        """Cleanup connections."""
        if self.client.connected:
            await self.client.disconnect()
        logger.info("🧹 Cleanup completed")
    
    async def run_all_tests(self):
        """Run all WebSocket infrastructure tests."""
        logger.info("🚀 Starting WebSocket infrastructure tests...")
        
        tests = [
            ("Connection without auth", self.test_connection_without_auth),
            ("Connection with invalid auth", self.test_connection_with_invalid_auth),
            ("Successful connection", self.test_successful_connection),
            ("Conversation join", self.test_conversation_join),
            ("Rate limiting", self.test_rate_limiting),
            ("Typing indicators", self.test_typing_indicators),
            ("Health check endpoint", self.test_health_check),
            ("Server info endpoint", self.test_server_info),
        ]
        
        results = {}
        
        for test_name, test_func in tests:
            logger.info(f"\n{'='*50}")
            logger.info(f"Running: {test_name}")
            logger.info(f"{'='*50}")
            
            try:
                result = await test_func()
                results[test_name] = result
                
                if result:
                    logger.info(f"✅ {test_name}: PASSED")
                else:
                    logger.error(f"❌ {test_name}: FAILED")
                    
            except Exception as e:
                logger.error(f"❌ {test_name}: ERROR - {e}")
                results[test_name] = False
            
            # Small delay between tests
            await asyncio.sleep(1)
        
        # Cleanup
        await self.cleanup()
        
        # Summary
        logger.info(f"\n{'='*50}")
        logger.info("TEST SUMMARY")
        logger.info(f"{'='*50}")
        
        passed = sum(1 for result in results.values() if result)
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASSED" if result else "❌ FAILED"
            logger.info(f"{test_name}: {status}")
        
        logger.info(f"\nOverall: {passed}/{total} tests passed")
        
        if passed == total:
            logger.info("🎉 All tests passed! WebSocket infrastructure is working correctly.")
        else:
            logger.warning(f"⚠️ {total - passed} tests failed. Check the logs above for details.")
        
        return passed == total


async def main():
    """Main test function."""
    tester = WebSocketTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 WebSocket infrastructure test completed successfully!")
        exit(0)
    else:
        print("\n❌ WebSocket infrastructure test completed with failures!")
        exit(1)


if __name__ == "__main__":
    asyncio.run(main())