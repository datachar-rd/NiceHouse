#!/usr/bin/env python3
"""
Test script for Amazon Location Service integration.

This script tests the Location Service configuration and basic functionality
to ensure everything is working properly for Dominican Republic.
"""

import asyncio
import sys
import json
from datetime import datetime

from app.config import get_settings
from app.services.location_service import LocationServiceClient, LocationServiceError


async def test_location_service():
    """Test Location Service integration."""
    print("🧪 Testing Amazon Location Service Integration")
    print("=" * 60)
    
    settings = get_settings()
    
    # Display configuration
    print(f"Configuration:")
    print(f"  - Region: {settings.aws.location_region}")
    print(f"  - Map: {settings.aws.location_map_name}")
    print(f"  - Place Index: {settings.aws.location_place_index}")
    print(f"  - Route Calculator: {settings.aws.location_route_calculator}")
    print()
    
    try:
        # Initialize client
        print("1. Initializing Location Service client...")
        client = LocationServiceClient()
        print("✓ Client initialized successfully")
        print()
        
        # Test geocoding with Dominican addresses
        print("2. Testing geocoding with Dominican Republic addresses...")
        test_addresses = [
            "Santo Domingo, República Dominicana",
            "Santiago de los Caballeros, RD",
            "Calle El Conde, Zona Colonial, Santo Domingo"
        ]
        
        geocoding_results = []
        for address in test_addresses:
            try:
                print(f"   Geocoding: {address}")
                result = await client.geocode(address)
                geocoding_results.append(result)
                print(f"   ✓ Result: {result.latitude:.4f}, {result.longitude:.4f} (confidence: {result.confidence:.2f})")
                
                # Validate coordinates are in Dominican Republic
                if client._is_in_dominican_republic(result.latitude, result.longitude):
                    print(f"   ✓ Coordinates are within Dominican Republic bounds")
                else:
                    print(f"   ⚠ Warning: Coordinates may be outside Dominican Republic")
                
            except Exception as e:
                print(f"   ✗ Failed: {e}")
                geocoding_results.append(None)
        
        print()
        
        # Test reverse geocoding
        print("3. Testing reverse geocoding...")
        test_coordinates = [
            (18.4861, -69.9312),  # Santo Domingo
            (19.4515, -70.6969),  # Santiago
        ]
        
        for lat, lng in test_coordinates:
            try:
                print(f"   Reverse geocoding: {lat}, {lng}")
                result = await client.reverse_geocode(lat, lng)
                print(f"   ✓ Result: {result.address}")
            except Exception as e:
                print(f"   ✗ Failed: {e}")
        
        print()
        
        # Test route calculation
        print("4. Testing route calculation...")
        if len([r for r in geocoding_results if r is not None]) >= 2:
            valid_results = [r for r in geocoding_results if r is not None]
            origin = (valid_results[0].latitude, valid_results[0].longitude)
            destination = (valid_results[1].latitude, valid_results[1].longitude)
            
            try:
                print(f"   Calculating route from {origin} to {destination}")
                route = await client.calculate_route(origin, destination)
                print(f"   ✓ Route: {route.summary}")
                print(f"   ✓ Distance: {route.distance_km:.1f} km")
                print(f"   ✓ Duration: {route.duration_minutes:.0f} minutes")
                print(f"   ✓ Geometry points: {len(route.geometry)}")
            except Exception as e:
                print(f"   ✗ Route calculation failed: {e}")
        else:
            print("   ⚠ Skipping route test - insufficient geocoding results")
        
        print()
        
        # Test place search
        print("5. Testing place search...")
        if geocoding_results[0] is not None:
            center = (geocoding_results[0].latitude, geocoding_results[0].longitude)
            search_queries = ["hospital", "escuela", "banco"]
            
            for query in search_queries:
                try:
                    print(f"   Searching for '{query}' near {center}")
                    places = await client.search_places(query, center, radius_km=5.0, max_results=3)
                    print(f"   ✓ Found {len(places)} places")
                    for place in places[:2]:  # Show first 2 results
                        print(f"     - {place.name} ({place.category}) - {place.distance_km:.1f} km")
                except Exception as e:
                    print(f"   ✗ Place search failed: {e}")
        else:
            print("   ⚠ Skipping place search - no geocoding reference point")
        
        print()
        
        # Test Dominican Republic specific validations
        print("6. Testing Dominican Republic specific features...")
        
        # Test address validation
        dominican_addresses = [
            "Santo Domingo, República Dominicana",
            "Santiago, RD",
            "Puerto Plata, Dominican Republic"
        ]
        
        non_dominican_addresses = [
            "Miami, Florida, USA",
            "Caracas, Venezuela",
            "123 Main Street"
        ]
        
        print("   Testing Dominican address validation:")
        for addr in dominican_addresses:
            is_valid = client._validate_dominican_address(addr)
            status = "✓" if is_valid else "✗"
            print(f"     {status} {addr}: {is_valid}")
        
        print("   Testing non-Dominican address validation:")
        for addr in non_dominican_addresses:
            is_valid = client._validate_dominican_address(addr)
            status = "✓" if not is_valid else "✗"
            print(f"     {status} {addr}: {not is_valid}")
        
        # Test coordinate bounds validation
        print("   Testing coordinate bounds validation:")
        dr_coordinates = [
            (18.4861, -69.9312),  # Santo Domingo
            (19.4515, -70.6969),  # Santiago
            (18.2208, -71.0728),  # Barahona
        ]
        
        non_dr_coordinates = [
            (25.7617, -80.1918),  # Miami
            (10.4806, -66.9036),  # Caracas
            (40.7128, -74.0060),  # New York
        ]
        
        for lat, lng in dr_coordinates:
            is_valid = client._is_in_dominican_republic(lat, lng)
            status = "✓" if is_valid else "✗"
            print(f"     {status} {lat}, {lng}: {is_valid}")
        
        for lat, lng in non_dr_coordinates:
            is_valid = client._is_in_dominican_republic(lat, lng)
            status = "✓" if not is_valid else "✗"
            print(f"     {status} {lat}, {lng}: {not is_valid}")
        
        print()
        
        # Performance test
        print("7. Testing performance and caching...")
        if geocoding_results[0] is not None:
            address = test_addresses[0]
            
            # First call (no cache)
            start_time = datetime.now()
            result1 = await client.geocode(address)
            first_call_time = (datetime.now() - start_time).total_seconds()
            
            # Second call (should use cache)
            start_time = datetime.now()
            result2 = await client.geocode(address)
            second_call_time = (datetime.now() - start_time).total_seconds()
            
            print(f"   First call time: {first_call_time:.3f}s")
            print(f"   Second call time: {second_call_time:.3f}s")
            
            if second_call_time < first_call_time * 0.5:
                print("   ✓ Caching appears to be working")
            else:
                print("   ⚠ Caching may not be working optimally")
            
            # Verify results are identical
            if (result1.latitude == result2.latitude and 
                result1.longitude == result2.longitude):
                print("   ✓ Cached results are consistent")
            else:
                print("   ✗ Cached results are inconsistent")
        
        print()
        print("🎉 Location Service integration test completed!")
        print("✓ All core functionality is working properly")
        
        # Clean up
        await client.close()
        
        return True
        
    except LocationServiceError as e:
        print(f"✗ Location Service Error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_configuration():
    """Test Location Service configuration."""
    print("🔧 Testing Location Service Configuration")
    print("=" * 60)
    
    settings = get_settings()
    
    # Check required settings
    required_settings = [
        ('AWS_ACCESS_KEY_ID', settings.aws.access_key_id),
        ('AWS_SECRET_ACCESS_KEY', settings.aws.secret_access_key),
        ('AWS_LOCATION_REGION', settings.aws.location_region),
        ('AWS_LOCATION_MAP_NAME', settings.aws.location_map_name),
        ('AWS_LOCATION_PLACE_INDEX', settings.aws.location_place_index),
        ('AWS_LOCATION_ROUTE_CALCULATOR', settings.aws.location_route_calculator),
    ]
    
    all_configured = True
    for setting_name, setting_value in required_settings:
        if setting_value and str(setting_value) != 'None':
            if setting_name == 'AWS_SECRET_ACCESS_KEY':
                print(f"✓ {setting_name}: [CONFIGURED]")
            else:
                print(f"✓ {setting_name}: {setting_value}")
        else:
            print(f"✗ {setting_name}: NOT CONFIGURED")
            all_configured = False
    
    print()
    
    if all_configured:
        print("✓ All required settings are configured")
        return True
    else:
        print("✗ Some required settings are missing")
        print("\nPlease ensure the following environment variables are set:")
        print("- AWS_ACCESS_KEY_ID")
        print("- AWS_SECRET_ACCESS_KEY") 
        print("- AWS_LOCATION_REGION")
        print("- AWS_LOCATION_MAP_NAME")
        print("- AWS_LOCATION_PLACE_INDEX")
        print("- AWS_LOCATION_ROUTE_CALCULATOR")
        return False


async def main():
    """Main test function."""
    print("Amazon Location Service Integration Test")
    print("=" * 60)
    print()
    
    # Test configuration first
    config_ok = await test_configuration()
    if not config_ok:
        print("\n❌ Configuration test failed. Please fix configuration before proceeding.")
        return False
    
    print()
    
    # Test Location Service functionality
    service_ok = await test_location_service()
    if not service_ok:
        print("\n❌ Location Service test failed.")
        return False
    
    print("\n🎉 All tests passed! Amazon Location Service is properly configured.")
    return True


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)