#!/usr/bin/env python3
"""
Quick test for Amazon Location Service configuration.
This script performs basic validation without requiring full AWS setup.
"""

import os
import sys
from pathlib import Path

def check_basic_config():
    """Check basic configuration without AWS calls."""
    print("🔍 Quick Location Service Configuration Check")
    print("=" * 50)
    
    # Check environment variables
    required_vars = [
        'AWS_ACCESS_KEY_ID',
        'AWS_SECRET_ACCESS_KEY', 
        'AWS_LOCATION_REGION',
        'AWS_LOCATION_MAP_NAME',
        'AWS_LOCATION_PLACE_INDEX',
        'AWS_LOCATION_ROUTE_CALCULATOR'
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if not value or value.strip() == '' or value in ['your-access-key', 'your-secret-key']:
            missing_vars.append(var)
        else:
            if 'SECRET' in var:
                print(f"✓ {var}: [SET]")
            else:
                print(f"✓ {var}: {value}")
    
    if missing_vars:
        print(f"\n❌ Missing configuration:")
        for var in missing_vars:
            print(f"   - {var}")
        print(f"\nPlease set these in your .env file")
        return False
    
    print(f"\n✅ Basic configuration looks good!")
    
    # Test Dominican Republic bounds validation
    print(f"\n🇩🇴 Testing Dominican Republic validation...")
    
    # Test coordinates (without AWS calls)
    test_coords = [
        (18.4861, -69.9312, "Santo Domingo"),
        (19.4515, -70.6969, "Santiago"), 
        (25.7617, -80.1918, "Miami (should fail)")
    ]
    
    for lat, lng, name in test_coords:
        in_dr = (17.5 <= lat <= 19.9) and (-72.0 <= lng <= -68.3)
        status = "✓" if (in_dr and "Miami" not in name) or (not in_dr and "Miami" in name) else "✗"
        print(f"   {status} {name}: {lat}, {lng} -> {'In DR' if in_dr else 'Outside DR'}")
    
    # Test address validation (without AWS calls)
    print(f"\n📍 Testing address validation...")
    test_addresses = [
        ("Santo Domingo, República Dominicana", True),
        ("Santiago, RD", True),
        ("Miami, Florida", False)
    ]
    
    for address, should_be_valid in test_addresses:
        dominican_keywords = ['santo domingo', 'santiago', 'república dominicana', 'rd', 'dominican republic']
        is_valid = any(keyword in address.lower() for keyword in dominican_keywords)
        status = "✓" if is_valid == should_be_valid else "✗"
        print(f"   {status} '{address}' -> {'Valid DR address' if is_valid else 'Not DR address'}")
    
    print(f"\n🎉 Quick test completed!")
    print(f"\nNext steps:")
    print(f"1. Run: python scripts/setup_location_service.py setup")
    print(f"2. Run: python scripts/test_location_service.py")
    
    return True

if __name__ == "__main__":
    success = check_basic_config()
    sys.exit(0 if success else 1)