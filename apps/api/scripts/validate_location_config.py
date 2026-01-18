#!/usr/bin/env python3
"""
Simple validation script for Amazon Location Service configuration.
This script validates the configuration without requiring AWS credentials.
"""

import os
import sys
from pathlib import Path

# Add the parent directory to the path so we can import app modules
sys.path.append(str(Path(__file__).parent.parent))

def validate_environment_variables():
    """Validate that all required environment variables are set."""
    print("🔧 Validating Amazon Location Service Configuration")
    print("=" * 60)
    
    required_vars = {
        'AWS_ACCESS_KEY_ID': 'AWS Access Key ID',
        'AWS_SECRET_ACCESS_KEY': 'AWS Secret Access Key',
        'AWS_LOCATION_REGION': 'AWS Location Service Region',
        'AWS_LOCATION_MAP_NAME': 'Location Service Map Name',
        'AWS_LOCATION_PLACE_INDEX': 'Location Service Place Index Name',
        'AWS_LOCATION_ROUTE_CALCULATOR': 'Location Service Route Calculator Name'
    }
    
    all_configured = True
    
    for var_name, description in required_vars.items():
        value = os.getenv(var_name)
        if value and value.strip() and value != 'your-access-key' and value != 'your-secret-key':
            if 'SECRET' in var_name:
                print(f"✓ {var_name}: [CONFIGURED]")
            else:
                print(f"✓ {var_name}: {value}")
        else:
            print(f"✗ {var_name}: NOT CONFIGURED")
            print(f"   Description: {description}")
            all_configured = False
    
    print()
    
    if all_configured:
        print("✅ All required environment variables are configured!")
        print()
        print("Next steps:")
        print("1. Ensure your AWS credentials have Location Service permissions")
        print("2. Run the setup script to create Location Service resources:")
        print("   python scripts/setup_location_service.py setup")
        print("3. Test the integration:")
        print("   python scripts/test_location_service.py")
        return True
    else:
        print("❌ Some required environment variables are missing.")
        print()
        print("Please add the following to your .env file:")
        print()
        for var_name, description in required_vars.items():
            if not os.getenv(var_name) or os.getenv(var_name).strip() == '':
                print(f"{var_name}=your-value-here  # {description}")
        print()
        print("For AWS credentials, you can:")
        print("1. Use AWS CLI: aws configure")
        print("2. Set environment variables directly")
        print("3. Use IAM roles (for EC2/ECS deployment)")
        return False

def validate_config_structure():
    """Validate the configuration structure."""
    print("📋 Validating Configuration Structure")
    print("=" * 60)
    
    try:
        # Try to import and validate settings
        from app.config import get_settings
        
        settings = get_settings()
        
        print("Configuration loaded successfully:")
        print(f"  - Environment: {settings.environment}")
        print(f"  - AWS Region: {settings.aws.region}")
        print(f"  - Location Region: {settings.aws.location_region}")
        print(f"  - Map Name: {settings.aws.location_map_name}")
        print(f"  - Place Index: {settings.aws.location_place_index}")
        print(f"  - Route Calculator: {settings.aws.location_route_calculator}")
        print()
        
        # Validate Dominican Republic specific settings
        if settings.aws.location_region in ['us-east-1', 'us-west-2', 'eu-west-1']:
            print("✓ Location Service region supports Dominican Republic")
        else:
            print("⚠ Warning: Selected region may have limited Dominican Republic coverage")
        
        print("✅ Configuration structure is valid!")
        return True
        
    except ImportError as e:
        print(f"❌ Failed to import configuration: {e}")
        print("Make sure you're running this from the correct directory")
        return False
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False

def show_iam_policy():
    """Show the required IAM policy."""
    print("🔐 Required IAM Permissions")
    print("=" * 60)
    
    print("Your AWS user/role needs the following permissions:")
    print()
    
    permissions = [
        "geo:CreateMap",
        "geo:CreatePlaceIndex", 
        "geo:CreateRouteCalculator",
        "geo:ListMaps",
        "geo:ListPlaceIndexes",
        "geo:ListRouteCalculators",
        "geo:SearchPlaceIndexForText",
        "geo:SearchPlaceIndexForPosition",
        "geo:CalculateRoute",
        "geo:GetMapTile",
        "geo:TagResource",
        "geo:UntagResource"
    ]
    
    for permission in permissions:
        print(f"  - {permission}")
    
    print()
    print("A complete IAM policy is available in:")
    print("  scripts/location_service_iam_policy.json")
    print()

def main():
    """Main validation function."""
    print("Amazon Location Service Configuration Validator")
    print("=" * 60)
    print()
    
    # Check environment variables
    env_ok = validate_environment_variables()
    print()
    
    # Check configuration structure
    config_ok = validate_config_structure()
    print()
    
    # Show IAM policy requirements
    show_iam_policy()
    
    if env_ok and config_ok:
        print("🎉 Configuration validation passed!")
        print("You can now proceed with setting up Amazon Location Service resources.")
        return True
    else:
        print("❌ Configuration validation failed.")
        print("Please fix the issues above before proceeding.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)