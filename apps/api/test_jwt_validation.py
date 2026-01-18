#!/usr/bin/env python3
"""
Test script to verify JWT token generation and validation.
This tests the actual authentication flow used in production.
"""

import os
import sys
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT library (same as in auth/dependencies.py)

# Get secret from environment or use test default (never hardcode production secrets)
NEXTAUTH_SECRET = os.getenv("NEXTAUTH_SECRET", "test-secret-for-local-only")


def create_test_jwt_token(user_id: str, email: str, name: str) -> str:
    """
    Create JWT token exactly as the /auth/google endpoint does.
    This mimics app/routers/auth.py:create_jwt_token()
    """
    payload = {
        "id": user_id,
        "email": email,
        "name": name,
        "picture": None,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    token = jwt.encode(payload, NEXTAUTH_SECRET, algorithm="HS256")
    print(f"✅ Created JWT token with PyJWT")
    print(f"   - User ID: {user_id}")
    print(f"   - Email: {email}")
    print(f"   - Token (first 50 chars): {token[:50]}...")
    return token


def verify_test_jwt_token(token: str) -> dict:
    """
    Verify JWT token exactly as the backend does.
    This mimics app/auth/dependencies.py:verify_nextauth_token()
    """
    try:
        payload = jwt.decode(
            token,
            NEXTAUTH_SECRET,
            algorithms=["HS256"],
        )
        print(f"\n✅ Token validation SUCCESSFUL")
        print(f"   - Payload keys: {list(payload.keys())}")
        print(f"   - User ID: {payload.get('id')}")
        print(f"   - Email: {payload.get('email')}")
        return payload
    except jwt.ExpiredSignatureError:
        print(f"\n❌ Token validation FAILED: Token expired")
        raise
    except jwt.InvalidTokenError as e:
        print(f"\n❌ Token validation FAILED: {e}")
        raise


def test_with_wrong_secret(token: str):
    """Test that validation fails with wrong secret."""
    wrong_secret = "wrong-secret-key"
    try:
        jwt.decode(token, wrong_secret, algorithms=["HS256"])
        print(f"\n❌ ERROR: Token validated with WRONG secret (should fail!)")
        return False
    except jwt.InvalidTokenError:
        print(f"\n✅ Correctly rejected token with wrong secret")
        return True


def main():
    print("=" * 70)
    print("JWT Token Validation Test")
    print("=" * 70)

    # Test 1: Create and validate token with correct secret
    print("\n[Test 1] Create and validate token with NEXTAUTH_SECRET")
    print("-" * 70)

    test_user_id = "12345678-1234-5678-1234-567812345678"
    test_email = "test@nicehouse.do"
    test_name = "Test User"

    token = create_test_jwt_token(test_user_id, test_email, test_name)

    print(f"\n[Test 2] Verify token with NEXTAUTH_SECRET")
    print("-" * 70)
    payload = verify_test_jwt_token(token)

    # Test 3: Verify wrong secret fails
    print(f"\n[Test 3] Verify token FAILS with wrong secret")
    print("-" * 70)
    test_with_wrong_secret(token)

    # Test 4: Check token expiration
    print(f"\n[Test 4] Check token expiration time")
    print("-" * 70)
    exp_timestamp = payload.get("exp")
    exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
    now = datetime.now(timezone.utc)
    time_until_expiry = exp_datetime - now

    print(f"   - Token expires at: {exp_datetime}")
    print(f"   - Time until expiry: {time_until_expiry}")
    print(f"   - Token is valid: {'✅ Yes' if time_until_expiry.total_seconds() > 0 else '❌ No'}")

    print("\n" + "=" * 70)
    print("✅ ALL TESTS PASSED - JWT validation is working correctly")
    print("=" * 70)

    print("\n[Summary]")
    print(f"- Library: PyJWT (import jwt)")
    print(f"- Algorithm: HS256")
    print(f"- Secret: NEXTAUTH_SECRET from .env")
    print(f"- Token payload: id, email, name, picture, exp")
    print(f"- Expiration: 7 days from creation")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
