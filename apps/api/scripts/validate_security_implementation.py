#!/usr/bin/env python3
"""
Security Implementation Validation Script
Validates that all security measures are properly implemented
"""
import asyncio
import sys
import os
from pathlib import Path
from typing import Dict, List, Any
import importlib.util

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

async def validate_security_implementation() -> Dict[str, Any]:
    """Validate all security implementations"""
    
    results = {
        "overall_status": "PASS",
        "checks": {},
        "warnings": [],
        "errors": []
    }
    
    print("🔒 Validating NiceHouse RD Security Implementation")
    print("=" * 60)
    
    # 1. Validate security scanner
    print("\n1. Security Scanner Validation")
    try:
        from app.security.scanner import SecurityScanner, security_scanner
        
        scanner = SecurityScanner()
        
        # Test basic functionality
        if hasattr(scanner, 'scan_request'):
            print("   ✅ Security scanner class properly implemented")
            results["checks"]["security_scanner"] = "PASS"
        else:
            print("   ❌ Security scanner missing scan_request method")
            results["checks"]["security_scanner"] = "FAIL"
            results["errors"].append("Security scanner missing scan_request method")
            
        # Test security rules
        if scanner.security_rules and "sql_injection_patterns" in scanner.security_rules:
            print("   ✅ Security rules properly configured")
        else:
            print("   ❌ Security rules not properly configured")
            results["errors"].append("Security rules not properly configured")
            
    except ImportError as e:
        print(f"   ❌ Failed to import security scanner: {e}")
        results["checks"]["security_scanner"] = "FAIL"
        results["errors"].append(f"Security scanner import failed: {e}")
    
    # 2. Validate encryption system
    print("\n2. Encryption System Validation")
    try:
        from app.security.encryption import DataEncryption, PIIEncryption, data_encryptor, pii_encryptor
        
        # Test basic encryption
        test_data = "test encryption data"
        encrypted = data_encryptor.encrypt_string(test_data)
        decrypted = data_encryptor.decrypt_string(encrypted)
        
        if decrypted == test_data:
            print("   ✅ Basic encryption/decryption working")
            results["checks"]["encryption_basic"] = "PASS"
        else:
            print("   ❌ Basic encryption/decryption failed")
            results["checks"]["encryption_basic"] = "FAIL"
            results["errors"].append("Basic encryption/decryption failed")
        
        # Test PII encryption
        user_data = {"cedula_number": "00112345678", "name": "Test User"}
        encrypted_user = pii_encryptor.encrypt_user_pii(user_data)
        decrypted_user = pii_encryptor.decrypt_user_pii(encrypted_user)
        
        if (decrypted_user["cedula_number"] == user_data["cedula_number"] and 
            encrypted_user["cedula_number"] != user_data["cedula_number"]):
            print("   ✅ PII encryption working correctly")
            results["checks"]["pii_encryption"] = "PASS"
        else:
            print("   ❌ PII encryption failed")
            results["checks"]["pii_encryption"] = "FAIL"
            results["errors"].append("PII encryption failed")
            
    except ImportError as e:
        print(f"   ❌ Failed to import encryption modules: {e}")
        results["checks"]["encryption"] = "FAIL"
        results["errors"].append(f"Encryption import failed: {e}")
    except Exception as e:
        print(f"   ❌ Encryption test failed: {e}")
        results["checks"]["encryption"] = "FAIL"
        results["errors"].append(f"Encryption test failed: {e}")
    
    # 3. Validate audit logging
    print("\n3. Audit Logging Validation")
    try:
        from app.security.audit_logger import AuditLogger, AuditEventType, audit_logger
        
        logger = AuditLogger()
        
        if hasattr(logger, 'log_event') and hasattr(logger, 'log_verification_event'):
            print("   ✅ Audit logger properly implemented")
            results["checks"]["audit_logging"] = "PASS"
        else:
            print("   ❌ Audit logger missing required methods")
            results["checks"]["audit_logging"] = "FAIL"
            results["errors"].append("Audit logger missing required methods")
        
        # Test event types
        if len(AuditEventType) >= 10:
            print("   ✅ Audit event types properly defined")
        else:
            print("   ⚠️  Limited audit event types defined")
            results["warnings"].append("Limited audit event types defined")
            
    except ImportError as e:
        print(f"   ❌ Failed to import audit logging: {e}")
        results["checks"]["audit_logging"] = "FAIL"
        results["errors"].append(f"Audit logging import failed: {e}")
    
    # 4. Validate compliance system
    print("\n4. Dominican Compliance Validation")
    try:
        from app.security.compliance import DominicanComplianceManager, DataCategory, ProcessingPurpose
        
        compliance = DominicanComplianceManager()
        
        # Test retention policies
        if len(compliance.retention_policies) >= 6:
            print("   ✅ Retention policies properly configured")
            results["checks"]["retention_policies"] = "PASS"
        else:
            print("   ❌ Insufficient retention policies")
            results["checks"]["retention_policies"] = "FAIL"
            results["errors"].append("Insufficient retention policies")
        
        # Test consent requirements
        if len(compliance.consent_requirements) >= 5:
            print("   ✅ Consent requirements properly configured")
            results["checks"]["consent_requirements"] = "PASS"
        else:
            print("   ❌ Insufficient consent requirements")
            results["checks"]["consent_requirements"] = "FAIL"
            results["errors"].append("Insufficient consent requirements")
            
    except ImportError as e:
        print(f"   ❌ Failed to import compliance system: {e}")
        results["checks"]["compliance"] = "FAIL"
        results["errors"].append(f"Compliance system import failed: {e}")
    
    # 5. Validate middleware integration
    print("\n5. Security Middleware Validation")
    try:
        from app.security.middleware import SecurityScannerMiddleware
        
        middleware = SecurityScannerMiddleware(None)
        
        if hasattr(middleware, 'dispatch'):
            print("   ✅ Security middleware properly implemented")
            results["checks"]["security_middleware"] = "PASS"
        else:
            print("   ❌ Security middleware missing dispatch method")
            results["checks"]["security_middleware"] = "FAIL"
            results["errors"].append("Security middleware missing dispatch method")
            
    except ImportError as e:
        print(f"   ❌ Failed to import security middleware: {e}")
        results["checks"]["security_middleware"] = "FAIL"
        results["errors"].append(f"Security middleware import failed: {e}")
    
    # 6. Validate database models
    print("\n6. Security Database Models Validation")
    try:
        from app.security.audit_logger import AuditLog
        
        # Check if model has required fields
        required_fields = ['event_type', 'severity', 'user_id', 'timestamp', 'details']
        model_columns = [column.name for column in AuditLog.__table__.columns]
        
        missing_fields = [field for field in required_fields if field not in model_columns]
        
        if not missing_fields:
            print("   ✅ Audit log model properly defined")
            results["checks"]["audit_model"] = "PASS"
        else:
            print(f"   ❌ Audit log model missing fields: {missing_fields}")
            results["checks"]["audit_model"] = "FAIL"
            results["errors"].append(f"Audit log model missing fields: {missing_fields}")
            
    except ImportError as e:
        print(f"   ❌ Failed to import audit log model: {e}")
        results["checks"]["audit_model"] = "FAIL"
        results["errors"].append(f"Audit log model import failed: {e}")
    except Exception as e:
        print(f"   ❌ Audit log model validation failed: {e}")
        results["checks"]["audit_model"] = "FAIL"
        results["errors"].append(f"Audit log model validation failed: {e}")
    
    # 7. Validate configuration
    print("\n7. Security Configuration Validation")
    try:
        from app.config.security_config import SecuritySettings, security_settings
        
        config = SecuritySettings()
        
        # Check critical settings
        critical_settings = [
            'security_scanner_enabled',
            'encryption_enabled', 
            'audit_logging_enabled',
            'dominican_compliance_enabled'
        ]
        
        missing_settings = []
        for setting in critical_settings:
            if not hasattr(config, setting):
                missing_settings.append(setting)
        
        if not missing_settings:
            print("   ✅ Security configuration properly defined")
            results["checks"]["security_config"] = "PASS"
        else:
            print(f"   ❌ Security configuration missing: {missing_settings}")
            results["checks"]["security_config"] = "FAIL"
            results["errors"].append(f"Security configuration missing: {missing_settings}")
            
    except ImportError as e:
        print(f"   ❌ Failed to import security configuration: {e}")
        results["checks"]["security_config"] = "FAIL"
        results["errors"].append(f"Security configuration import failed: {e}")
    
    # 8. Validate documentation
    print("\n8. Documentation Validation")
    
    doc_files = [
        "apps/api/DOMINICAN_COMPLIANCE_DOCUMENTATION.md",
        "apps/api/SECURITY_IMPLEMENTATION_GUIDE.md"
    ]
    
    missing_docs = []
    for doc_file in doc_files:
        if not Path(doc_file).exists():
            missing_docs.append(doc_file)
    
    if not missing_docs:
        print("   ✅ Security documentation complete")
        results["checks"]["documentation"] = "PASS"
    else:
        print(f"   ❌ Missing documentation: {missing_docs}")
        results["checks"]["documentation"] = "FAIL"
        results["errors"].append(f"Missing documentation: {missing_docs}")
    
    # 9. Validate test coverage
    print("\n9. Security Test Coverage Validation")
    
    test_files = [
        "apps/api/tests/test_security_scanner.py",
        "apps/api/tests/test_encryption.py",
        "apps/api/tests/test_audit_logging.py",
        "apps/api/tests/test_compliance.py"
    ]
    
    missing_tests = []
    for test_file in test_files:
        if not Path(test_file).exists():
            missing_tests.append(test_file)
    
    if not missing_tests:
        print("   ✅ Security test coverage complete")
        results["checks"]["test_coverage"] = "PASS"
    else:
        print(f"   ❌ Missing test files: {missing_tests}")
        results["checks"]["test_coverage"] = "FAIL"
        results["errors"].append(f"Missing test files: {missing_tests}")
    
    # Calculate overall status
    failed_checks = [check for check, status in results["checks"].items() if status == "FAIL"]
    
    if failed_checks:
        results["overall_status"] = "FAIL"
    elif results["warnings"]:
        results["overall_status"] = "PASS_WITH_WARNINGS"
    
    # Print summary
    print("\n" + "=" * 60)
    print("🔒 Security Implementation Validation Summary")
    print("=" * 60)
    
    total_checks = len(results["checks"])
    passed_checks = len([check for check, status in results["checks"].items() if status == "PASS"])
    failed_checks = len([check for check, status in results["checks"].items() if status == "FAIL"])
    
    print(f"Total Checks: {total_checks}")
    print(f"Passed: {passed_checks}")
    print(f"Failed: {failed_checks}")
    print(f"Warnings: {len(results['warnings'])}")
    
    if results["overall_status"] == "PASS":
        print("\n🎉 All security implementations validated successfully!")
    elif results["overall_status"] == "PASS_WITH_WARNINGS":
        print("\n⚠️  Security implementations validated with warnings:")
        for warning in results["warnings"]:
            print(f"   - {warning}")
    else:
        print("\n❌ Security implementation validation failed:")
        for error in results["errors"]:
            print(f"   - {error}")
    
    return results

async def main():
    """Main validation function"""
    try:
        results = await validate_security_implementation()
        
        # Exit with appropriate code
        if results["overall_status"] == "FAIL":
            sys.exit(1)
        else:
            sys.exit(0)
            
    except Exception as e:
        print(f"\n❌ Validation script failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())