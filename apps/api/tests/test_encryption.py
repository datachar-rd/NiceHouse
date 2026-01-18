"""
Tests for data encryption functionality
"""

import pytest

from app.security.encryption import (
    DataEncryption,
    PIIEncryption,
    data_encryptor,
    pii_encryptor,
)


class TestDataEncryption:
    """Test basic data encryption functionality"""

    @pytest.fixture
    def encryptor(self):
        return DataEncryption()

    def test_string_encryption_decryption(self, encryptor):
        """Test basic string encryption and decryption"""
        original_text = "This is sensitive data"

        # Encrypt
        encrypted = encryptor.encrypt_string(original_text)
        assert encrypted != original_text
        assert len(encrypted) > len(original_text)

        # Decrypt
        decrypted = encryptor.decrypt_string(encrypted)
        assert decrypted == original_text

    def test_empty_string_handling(self, encryptor):
        """Test handling of empty strings"""
        assert encryptor.encrypt_string("") == ""
        assert encryptor.decrypt_string("") == ""
        assert encryptor.encrypt_string(None) is None
        assert encryptor.decrypt_string(None) is None

    def test_dict_encryption_decryption(self, encryptor):
        """Test dictionary field encryption"""
        original_data = {
            "name": "Juan Pérez",
            "cedula": "00112345678",
            "email": "juan@example.com",
            "public_field": "not encrypted",
        }

        fields_to_encrypt = ["name", "cedula"]

        # Encrypt specific fields
        encrypted_data = encryptor.encrypt_dict(original_data, fields_to_encrypt)

        assert encrypted_data["name"] != original_data["name"]
        assert encrypted_data["cedula"] != original_data["cedula"]
        assert encrypted_data["email"] == original_data["email"]  # Not encrypted
        assert encrypted_data["public_field"] == original_data["public_field"]

        # Decrypt specific fields
        decrypted_data = encryptor.decrypt_dict(encrypted_data, fields_to_encrypt)

        assert decrypted_data["name"] == original_data["name"]
        assert decrypted_data["cedula"] == original_data["cedula"]
        assert decrypted_data["email"] == original_data["email"]
        assert decrypted_data["public_field"] == original_data["public_field"]

    def test_hash_sensitive_data(self, encryptor):
        """Test sensitive data hashing"""
        sensitive_data = "your-password"

        # Hash with generated salt
        hashed, salt = encryptor.hash_sensitive_data(sensitive_data)

        assert hashed != sensitive_data
        assert len(salt) > 0
        assert len(hashed) > 0

        # Verify hash
        assert encryptor.verify_hashed_data(sensitive_data, hashed, salt)
        assert not encryptor.verify_hashed_data("wrong_password", hashed, salt)

    def test_hash_with_custom_salt(self, encryptor):
        """Test hashing with custom salt"""
        sensitive_data = "your-password"
        custom_salt = "custom_salt_value"

        hashed, returned_salt = encryptor.hash_sensitive_data(
            sensitive_data, custom_salt
        )

        assert returned_salt == custom_salt
        assert encryptor.verify_hashed_data(sensitive_data, hashed, custom_salt)

    def test_encryption_consistency(self, encryptor):
        """Test that encryption produces different results each time"""
        text = "consistent test"

        encrypted1 = encryptor.encrypt_string(text)
        encrypted2 = encryptor.encrypt_string(text)

        # Should be different due to random IV
        assert encrypted1 != encrypted2

        # But both should decrypt to same value
        assert encryptor.decrypt_string(encrypted1) == text
        assert encryptor.decrypt_string(encrypted2) == text


class TestPIIEncryption:
    """Test PII-specific encryption functionality"""

    @pytest.fixture
    def pii_encryptor_instance(self):
        return PIIEncryption()

    def test_user_pii_encryption(self, pii_encryptor_instance):
        """Test user PII encryption"""
        user_data = {
            "id": "user-123",
            "cedula_number": "00112345678",
            "full_name": "María González",
            "phone_number": "+1-809-555-0123",
            "email": "maria@example.com",
            "address": "Calle Principal 123, Santo Domingo",
            "public_info": "This is public",
        }

        # Encrypt PII fields
        encrypted_data = pii_encryptor_instance.encrypt_user_pii(user_data)

        # PII fields should be encrypted
        assert encrypted_data["cedula_number"] != user_data["cedula_number"]
        assert encrypted_data["full_name"] != user_data["full_name"]
        assert encrypted_data["phone_number"] != user_data["phone_number"]
        assert encrypted_data["address"] != user_data["address"]

        # Non-PII fields should remain unchanged
        assert encrypted_data["id"] == user_data["id"]
        assert encrypted_data["public_info"] == user_data["public_info"]

        # Decrypt and verify
        decrypted_data = pii_encryptor_instance.decrypt_user_pii(encrypted_data)

        assert decrypted_data["cedula_number"] == user_data["cedula_number"]
        assert decrypted_data["full_name"] == user_data["full_name"]
        assert decrypted_data["phone_number"] == user_data["phone_number"]
        assert decrypted_data["address"] == user_data["address"]

    def test_verification_data_encryption(self, pii_encryptor_instance):
        """Test verification data encryption"""
        verification_data = {
            "id": "verification-123",
            "document_number": "00112345678",
            "extracted_data": {"name": "Juan Pérez", "birth_date": "1990-01-01"},
            "document_front_url": "s3://bucket/doc_front.jpg",
            "document_back_url": "s3://bucket/doc_back.jpg",
            "selfie_url": "s3://bucket/selfie.jpg",
            "status": "pending",
        }

        # Encrypt sensitive fields
        encrypted_data = pii_encryptor_instance.encrypt_verification_data(
            verification_data
        )

        # Sensitive fields should be encrypted
        assert encrypted_data["document_number"] != verification_data["document_number"]
        assert encrypted_data["extracted_data"] != verification_data["extracted_data"]
        assert (
            encrypted_data["document_front_url"]
            != verification_data["document_front_url"]
        )

        # Non-sensitive fields should remain unchanged
        assert encrypted_data["id"] == verification_data["id"]
        assert encrypted_data["status"] == verification_data["status"]

        # Decrypt and verify
        decrypted_data = pii_encryptor_instance.decrypt_verification_data(
            encrypted_data
        )

        assert decrypted_data["document_number"] == verification_data["document_number"]
        assert decrypted_data["extracted_data"] == verification_data["extracted_data"]
        assert (
            decrypted_data["document_front_url"]
            == verification_data["document_front_url"]
        )

    def test_data_masking(self, pii_encryptor_instance):
        """Test data masking for display"""
        sensitive_data = "1234567890"

        masked = pii_encryptor_instance.mask_sensitive_data(
            sensitive_data, visible_chars=4
        )
        assert masked == "1234******"

        # Test with short data
        short_data = "123"
        masked_short = pii_encryptor_instance.mask_sensitive_data(
            short_data, visible_chars=4
        )
        assert masked_short == "***"

    def test_cedula_masking(self, pii_encryptor_instance):
        """Test Dominican cedula masking"""
        cedula = "00112345678"
        masked = pii_encryptor_instance.mask_cedula(cedula)
        assert masked == "001-****5678"

        # Test with formatted cedula
        formatted_cedula = "001-1234567-8"
        masked_formatted = pii_encryptor_instance.mask_cedula(formatted_cedula)
        assert masked_formatted == "001-****567-8"

        # Test with empty cedula
        assert pii_encryptor_instance.mask_cedula("") == ""
        assert pii_encryptor_instance.mask_cedula(None) == ""

    def test_phone_masking(self, pii_encryptor_instance):
        """Test phone number masking"""
        phone = "+18095550123"
        masked = pii_encryptor_instance.mask_phone(phone)
        assert masked == "+18****0123"

        # Test with short phone
        short_phone = "555-0123"
        masked_short = pii_encryptor_instance.mask_phone(short_phone)
        assert masked_short == "55****23"

        # Test with empty phone
        assert pii_encryptor_instance.mask_phone("") == ""
        assert pii_encryptor_instance.mask_phone(None) == ""


class TestEncryptionIntegration:
    """Integration tests for encryption system"""

    def test_global_encryptor_instances(self):
        """Test that global encryptor instances work correctly"""
        test_data = "test encryption data"

        # Test global data encryptor
        encrypted = data_encryptor.encrypt_string(test_data)
        decrypted = data_encryptor.decrypt_string(encrypted)
        assert decrypted == test_data

        # Test global PII encryptor
        user_data = {"cedula_number": "00112345678", "name": "Test User"}
        encrypted_user = pii_encryptor.encrypt_user_pii(user_data)
        decrypted_user = pii_encryptor.decrypt_user_pii(encrypted_user)
        assert decrypted_user["cedula_number"] == user_data["cedula_number"]
        assert decrypted_user["name"] == user_data["name"]

    def test_encryption_with_special_characters(self):
        """Test encryption with special characters and Unicode"""
        special_data = "Ñoño José María @ #$%^&*()_+ áéíóú"

        encrypted = data_encryptor.encrypt_string(special_data)
        decrypted = data_encryptor.decrypt_string(encrypted)

        assert decrypted == special_data

    def test_large_data_encryption(self):
        """Test encryption of large data"""
        large_data = "x" * 10000  # 10KB of data

        encrypted = data_encryptor.encrypt_string(large_data)
        decrypted = data_encryptor.decrypt_string(encrypted)

        assert decrypted == large_data
        assert len(encrypted) > len(large_data)  # Encrypted should be larger

    def test_encryption_error_handling(self):
        """Test encryption error handling"""
        # Test with invalid encrypted data
        with pytest.raises(Exception):
            data_encryptor.decrypt_string("invalid_encrypted_data")

        # Test with corrupted encrypted data
        valid_encrypted = data_encryptor.encrypt_string("test")
        corrupted = valid_encrypted[:-5] + "xxxxx"  # Corrupt the end

        with pytest.raises(Exception):
            data_encryptor.decrypt_string(corrupted)


class TestEncryptionPerformance:
    """Performance tests for encryption"""

    def test_encryption_performance(self):
        """Test encryption performance"""
        import time

        test_data = "Performance test data " * 100  # ~2KB

        # Measure encryption time
        start_time = time.time()
        for _ in range(100):
            encrypted = data_encryptor.encrypt_string(test_data)
        encryption_time = time.time() - start_time

        # Measure decryption time
        start_time = time.time()
        for _ in range(100):
            decrypted = data_encryptor.decrypt_string(encrypted)
        decryption_time = time.time() - start_time

        # Should be reasonably fast (under 1 second for 100 operations)
        assert encryption_time < 1.0, f"Encryption too slow: {encryption_time:.3f}s"
        assert decryption_time < 1.0, f"Decryption too slow: {decryption_time:.3f}s"

    def test_pii_encryption_performance(self):
        """Test PII encryption performance with realistic data"""
        import time

        user_data = {
            "cedula_number": "00112345678",
            "full_name": "María José González Pérez",
            "phone_number": "+1-809-555-0123",
            "email": "maria.gonzalez@example.com",
            "address": "Calle Principal 123, Apartamento 4B, Santo Domingo Este, República Dominicana",
        }

        # Measure PII encryption time
        start_time = time.time()
        for _ in range(100):
            encrypted = pii_encryptor.encrypt_user_pii(user_data)
        encryption_time = time.time() - start_time

        # Measure PII decryption time
        start_time = time.time()
        for _ in range(100):
            decrypted = pii_encryptor.decrypt_user_pii(encrypted)
        decryption_time = time.time() - start_time

        # Should be reasonably fast
        assert encryption_time < 2.0, f"PII encryption too slow: {encryption_time:.3f}s"
        assert decryption_time < 2.0, f"PII decryption too slow: {decryption_time:.3f}s"
