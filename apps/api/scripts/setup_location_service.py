#!/usr/bin/env python3
"""
Script to set up Amazon Location Service resources for NiceHouse RD.

This script creates the necessary Location Service resources:
- Map for displaying tiles
- Place index for geocoding and search
- Route calculator for navigation

Run this script once to set up the infrastructure.
"""

import boto3
import json
import sys
from botocore.exceptions import ClientError
from app.config import get_settings

def setup_location_service():
    """Set up Amazon Location Service resources."""
    settings = get_settings()
    
    # Validate configuration
    if not settings.aws.access_key_id or not settings.aws.secret_access_key:
        print("❌ AWS credentials not configured. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
        return False
    
    # Initialize Location Service client with proper configuration
    from botocore.config import Config
    
    config = Config(
        region_name=settings.aws.location_region,
        retries={
            'max_attempts': 3,
            'mode': 'adaptive'
        }
    )
    
    location_client = boto3.client(
        'location',
        aws_access_key_id=settings.aws.access_key_id,
        aws_secret_access_key=settings.aws.secret_access_key.get_secret_value() if settings.aws.secret_access_key else None,
        region_name=settings.aws.location_region,
        config=config
    )
    
    print("Setting up Amazon Location Service resources...")
    
    # 1. Create Map optimized for Dominican Republic
    try:
        print(f"Creating map: {settings.aws.location_map_name}")
        location_client.create_map(
            MapName=settings.aws.location_map_name,
            Configuration={
                'Style': 'VectorEsriStreets'  # Best style for Dominican Republic streets and landmarks
            },
            Description='NiceHouse RD interactive map for property visualization in Dominican Republic',
            Tags={
                'Project': 'NiceHouse-RD',
                'Environment': settings.environment,
                'Purpose': 'Property-Map-Display',
                'Country': 'Dominican-Republic',
                'Region': 'Caribbean'
            }
        )
        print(f"✓ Map '{settings.aws.location_map_name}' created successfully")
        print("  - Optimized for Dominican Republic street display")
        print("  - Supports property marker visualization")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConflictException':
            print(f"✓ Map '{settings.aws.location_map_name}' already exists")
        else:
            print(f"✗ Error creating map: {e}")
            return False
    
    # 2. Create Place Index optimized for Dominican Republic
    try:
        print(f"Creating place index: {settings.aws.location_place_index}")
        location_client.create_place_index(
            IndexName=settings.aws.location_place_index,
            DataSource='Esri',  # Excellent coverage for Dominican Republic addresses and POIs
            Description='NiceHouse RD place index for Dominican Republic geocoding and address search',
            DataSourceConfiguration={
                'IntendedUse': 'SingleUse'  # Cost-effective for our use case
            },
            Tags={
                'Project': 'NiceHouse-RD',
                'Environment': settings.environment,
                'Purpose': 'Geocoding-Search',
                'Country': 'Dominican-Republic',
                'DataSource': 'Esri'
            }
        )
        print(f"✓ Place index '{settings.aws.location_place_index}' created successfully")
        print("  - Optimized for Dominican Republic addresses")
        print("  - Supports geocoding and reverse geocoding")
        print("  - Includes local points of interest")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConflictException':
            print(f"✓ Place index '{settings.aws.location_place_index}' already exists")
        else:
            print(f"✗ Error creating place index: {e}")
            return False
    
    # 3. Create Route Calculator optimized for Dominican Republic
    try:
        print(f"Creating route calculator: {settings.aws.location_route_calculator}")
        location_client.create_route_calculator(
            CalculatorName=settings.aws.location_route_calculator,
            DataSource='Esri',  # Excellent road network data for Dominican Republic
            Description='NiceHouse RD route calculator for Dominican Republic navigation and distance calculation',
            Tags={
                'Project': 'NiceHouse-RD',
                'Environment': settings.environment,
                'Purpose': 'Route-Navigation',
                'Country': 'Dominican-Republic',
                'DataSource': 'Esri'
            }
        )
        print(f"✓ Route calculator '{settings.aws.location_route_calculator}' created successfully")
        print("  - Optimized for Dominican Republic road network")
        print("  - Supports Car, Walking, and Truck routing")
        print("  - Includes traffic-aware routing capabilities")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConflictException':
            print(f"✓ Route calculator '{settings.aws.location_route_calculator}' already exists")
        else:
            print(f"✗ Error creating route calculator: {e}")
            return False
    
    print("\n🎉 Amazon Location Service setup completed successfully!")
    print("\nCreated resources:")
    print(f"  - Map: {settings.aws.location_map_name}")
    print(f"  - Place Index: {settings.aws.location_place_index}")
    print(f"  - Route Calculator: {settings.aws.location_route_calculator}")
    print(f"  - Region: {settings.aws.location_region}")
    
    print("\nNext steps:")
    print("1. Ensure your AWS credentials have the necessary Location Service permissions")
    print("2. Test the geocoding API endpoints")
    print("3. Configure the frontend map components")
    
    return True

def cleanup_location_service():
    """Clean up Amazon Location Service resources (for development/testing)."""
    settings = get_settings()
    
    location_client = boto3.client(
        'location',
        aws_access_key_id=settings.aws.access_key_id,
        aws_secret_access_key=settings.aws.secret_access_key.get_secret_value() if settings.aws.secret_access_key else None,
        region_name=settings.aws.location_region
    )
    
    print("Cleaning up Amazon Location Service resources...")
    
    resources = [
        ('route_calculator', settings.aws.location_route_calculator, location_client.delete_route_calculator),
        ('place_index', settings.aws.location_place_index, location_client.delete_place_index),
        ('map', settings.aws.location_map_name, location_client.delete_map)
    ]
    
    for resource_type, resource_name, delete_func in resources:
        try:
            print(f"Deleting {resource_type}: {resource_name}")
            if resource_type == 'route_calculator':
                delete_func(CalculatorName=resource_name)
            elif resource_type == 'place_index':
                delete_func(IndexName=resource_name)
            elif resource_type == 'map':
                delete_func(MapName=resource_name)
            print(f"✓ {resource_type.title()} '{resource_name}' deleted successfully")
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceNotFoundException':
                print(f"✓ {resource_type.title()} '{resource_name}' does not exist")
            else:
                print(f"✗ Error deleting {resource_type}: {e}")

def check_permissions():
    """Check if AWS credentials have necessary Location Service permissions."""
    settings = get_settings()
    
    location_client = boto3.client(
        'location',
        aws_access_key_id=settings.aws.access_key_id,
        aws_secret_access_key=settings.aws.secret_access_key.get_secret_value() if settings.aws.secret_access_key else None,
        region_name=settings.aws.location_region
    )
    
    print("Checking AWS Location Service permissions...")
    
    try:
        # Try to list maps (basic read permission)
        response = location_client.list_maps()
        print("✓ Read permissions: OK")
        
        # Check if our resources exist
        maps = [m['MapName'] for m in response.get('Entries', [])]
        if settings.aws.location_map_name in maps:
            print(f"✓ Map '{settings.aws.location_map_name}' exists")
        else:
            print(f"⚠ Map '{settings.aws.location_map_name}' not found")
        
        # Check place indexes
        response = location_client.list_place_indexes()
        indexes = [i['IndexName'] for i in response.get('Entries', [])]
        if settings.aws.location_place_index in indexes:
            print(f"✓ Place index '{settings.aws.location_place_index}' exists")
        else:
            print(f"⚠ Place index '{settings.aws.location_place_index}' not found")
        
        # Check route calculators
        response = location_client.list_route_calculators()
        calculators = [c['CalculatorName'] for c in response.get('Entries', [])]
        if settings.aws.location_route_calculator in calculators:
            print(f"✓ Route calculator '{settings.aws.location_route_calculator}' exists")
        else:
            print(f"⚠ Route calculator '{settings.aws.location_route_calculator}' not found")
        
        return True
        
    except ClientError as e:
        print(f"✗ Permission check failed: {e}")
        print("\nRequired IAM permissions:")
        print("- location:ListMaps")
        print("- location:ListPlaceIndexes") 
        print("- location:ListRouteCalculators")
        print("- location:CreateMap")
        print("- location:CreatePlaceIndex")
        print("- location:CreateRouteCalculator")
        print("- location:SearchPlaceIndexForText")
        print("- location:SearchPlaceIndexForPosition")
        print("- location:CalculateRoute")
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "setup":
            setup_location_service()
        elif command == "cleanup":
            cleanup_location_service()
        elif command == "check":
            check_permissions()
        else:
            print("Usage: python setup_location_service.py [setup|cleanup|check]")
    else:
        setup_location_service()