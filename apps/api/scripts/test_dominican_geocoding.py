#!/usr/bin/env python3
"""
Script to test Dominican Republic geocoding functionality.
This script validates the enhanced geocoding features for Dominican addresses.
"""

import asyncio
import sys
import os
import json
from typing import List, Dict, Any
from datetime import datetime

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.location_service import LocationServiceClient, GeocodingError


class DominicanGeocodingTester:
    """Test suite for Dominican Republic geocoding functionality."""
    
    def __init__(self):
        self.client = LocationServiceClient()
        self.test_results = []
        
        # Test data
        self.dominican_addresses = [
            "Santo Domingo, República Dominicana",
            "Santiago de los Caballeros, RD",
            "Puerto Plata, Dominican Republic",
            "Zona Colonial, Santo Domingo, RD",
            "Piantini, Santo Domingo, República Dominicana",
            "Calle El Conde, Santo Domingo, RD",
            "Malecón de Santo Domingo, Distrito Nacional",
            "Punta Cana, La Altagracia, RD",
            "Bávaro, Punta Cana, República Dominicana",
            "Sosúa, Puerto Plata, RD"
        ]
        
        self.non_dominican_addresses = [
            "Miami, Florida, USA",
            "Caracas, Venezuela",
            "San Juan, Puerto Rico",
            "Havana, Cuba",
            "New York, NY, USA"
        ]
        
        self.dominican_coordinates = [
            (18.4861, -69.9312),  # Santo Domingo
            (19.4515, -70.6969),  # Santiago
            (19.7930, -70.6869),  # Puerto Plata
            (18.5601, -68.3725),  # Punta Cana
            (19.2044, -69.3365),  # Samaná
        ]
        
        self.non_dominican_coordinates = [
            (25.7617, -80.1918),  # Miami
            (10.4806, -66.9036),  # Caracas
            (18.2208, -66.5901),  # San Juan, PR
        ]
    
    def test_dominican_address_validation(self) -> Dict[str, Any]:
        """Test Dominican address validation."""
        print("Testing Dominican address validation...")
        
        results = {
            'test_name': 'Dominican Address Validation',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Test valid Dominican addresses
        for address in self.dominican_addresses:
            is_valid = self.client._validate_dominican_address(address)
            if is_valid:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: '{address}' correctly identified as Dominican")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: '{address}' not identified as Dominican")
        
        # Test invalid non-Dominican addresses
        for address in self.non_dominican_addresses:
            is_valid = self.client._validate_dominican_address(address)
            if not is_valid:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: '{address}' correctly rejected as non-Dominican")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: '{address}' incorrectly identified as Dominican")
        
        return results
    
    def test_coordinate_bounds_validation(self) -> Dict[str, Any]:
        """Test Dominican Republic coordinate bounds validation."""
        print("Testing coordinate bounds validation...")
        
        results = {
            'test_name': 'Coordinate Bounds Validation',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Test valid Dominican coordinates
        for lat, lng in self.dominican_coordinates:
            is_valid = self.client._is_in_dominican_republic(lat, lng)
            if is_valid:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: ({lat}, {lng}) correctly identified as within DR bounds")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: ({lat}, {lng}) not identified as within DR bounds")
        
        # Test invalid non-Dominican coordinates
        for lat, lng in self.non_dominican_coordinates:
            is_valid = self.client._is_in_dominican_republic(lat, lng)
            if not is_valid:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: ({lat}, {lng}) correctly identified as outside DR bounds")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: ({lat}, {lng}) incorrectly identified as within DR bounds")
        
        return results
    
    def test_address_normalization(self) -> Dict[str, Any]:
        """Test address normalization for caching."""
        print("Testing address normalization...")
        
        results = {
            'test_name': 'Address Normalization',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        test_cases = [
            ("Santo Domingo, República Dominicana", "santo domingo, rd"),
            ("SANTIAGO DE LOS CABALLEROS, RD", "santiago, rd"),
            ("Puerto   Plata,   Dominican Republic", "puerto plata, rd"),
            ("San Pedro de Macorís, República Dominicana", "san pedro de macoris, rd"),
            ("Santo Domingo de Guzmán, RD", "santo domingo, rd")
        ]
        
        for original, expected in test_cases:
            normalized = self.client._normalize_address_for_cache(original)
            if normalized == expected:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: '{original}' → '{normalized}'")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: '{original}' → '{normalized}' (expected '{expected}')")
        
        return results
    
    def test_distance_calculations(self) -> Dict[str, Any]:
        """Test distance calculations between Dominican cities."""
        print("Testing distance calculations...")
        
        results = {
            'test_name': 'Distance Calculations',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Known distances between major Dominican cities (approximate)
        test_cases = [
            # (city1_coords, city2_coords, expected_distance_km, tolerance, description)
            ((18.4861, -69.9312), (19.4515, -70.6969), 155, 15, "Santo Domingo to Santiago"),
            ((18.4861, -69.9312), (19.7930, -70.6869), 220, 20, "Santo Domingo to Puerto Plata"),
            ((18.4861, -69.9312), (18.5601, -68.3725), 180, 20, "Santo Domingo to Punta Cana"),
            ((19.4515, -70.6969), (19.7930, -70.6869), 65, 10, "Santiago to Puerto Plata"),
        ]
        
        for (lat1, lng1), (lat2, lng2), expected_km, tolerance, description in test_cases:
            calculated_distance = self.client._calculate_distance(lat1, lng1, lat2, lng2)
            
            if abs(calculated_distance - expected_km) <= tolerance:
                results['passed'] += 1
                results['details'].append(
                    f"✓ PASS: {description} = {calculated_distance:.1f}km "
                    f"(expected {expected_km}±{tolerance}km)"
                )
            else:
                results['failed'] += 1
                results['details'].append(
                    f"✗ FAIL: {description} = {calculated_distance:.1f}km "
                    f"(expected {expected_km}±{tolerance}km)"
                )
        
        return results
    
    def test_cache_ttl_logic(self) -> Dict[str, Any]:
        """Test cache TTL logic based on confidence."""
        print("Testing cache TTL logic...")
        
        results = {
            'test_name': 'Cache TTL Logic',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        from app.services.location_service import GeocodeResult
        
        test_cases = [
            (0.95, self.client.cache_ttl * 2, "High confidence (0.95)"),
            (0.85, self.client.cache_ttl, "Medium confidence (0.85)"),
            (0.5, self.client.cache_ttl // 2, "Low confidence (0.5)"),
        ]
        
        for confidence, expected_ttl, description in test_cases:
            result = GeocodeResult(
                address="Test Address",
                latitude=18.4861,
                longitude=-69.9312,
                confidence=confidence,
                country='DO'
            )
            
            actual_ttl = self.client._get_cache_ttl_for_result(result)
            
            if actual_ttl == expected_ttl:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: {description} → {actual_ttl}s TTL")
            else:
                results['failed'] += 1
                results['details'].append(
                    f"✗ FAIL: {description} → {actual_ttl}s TTL (expected {expected_ttl}s)"
                )
        
        return results
    
    def test_dominican_address_formatting(self) -> Dict[str, Any]:
        """Test Dominican address formatting."""
        print("Testing Dominican address formatting...")
        
        results = {
            'test_name': 'Dominican Address Formatting',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        test_cases = [
            (
                {
                    'Street': 'Calle El Conde',
                    'AddressNumber': '123',
                    'Municipality': 'Santo Domingo',
                    'Region': 'Distrito Nacional'
                },
                'Calle El Conde 123, Santo Domingo, Distrito Nacional, República Dominicana'
            ),
            (
                {
                    'Municipality': 'Santiago',
                    'Region': 'Santiago'
                },
                'Santiago, República Dominicana'
            ),
            (
                {
                    'Street': 'Avenida Winston Churchill',
                    'Municipality': 'Santo Domingo'
                },
                'Avenida Winston Churchill, Santo Domingo, República Dominicana'
            )
        ]
        
        for place_data, expected in test_cases:
            formatted = self.client._format_dominican_address(place_data)
            if formatted == expected:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: Formatted correctly → '{formatted}'")
            else:
                results['failed'] += 1
                results['details'].append(
                    f"✗ FAIL: Got '{formatted}', expected '{expected}'"
                )
        
        return results
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all tests and return comprehensive results."""
        print("=" * 60)
        print("DOMINICAN REPUBLIC GEOCODING TEST SUITE")
        print("=" * 60)
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Run all tests
        test_methods = [
            self.test_dominican_address_validation,
            self.test_coordinate_bounds_validation,
            self.test_address_normalization,
            self.test_distance_calculations,
            self.test_cache_ttl_logic,
            self.test_dominican_address_formatting
        ]
        
        all_results = []
        total_passed = 0
        total_failed = 0
        
        for test_method in test_methods:
            try:
                result = test_method()
                all_results.append(result)
                total_passed += result['passed']
                total_failed += result['failed']
                
                # Print test summary
                print(f"{result['test_name']}: {result['passed']} passed, {result['failed']} failed")
                
                # Print details if there are failures
                if result['failed'] > 0:
                    print("  Details:")
                    for detail in result['details']:
                        if detail.startswith('✗'):
                            print(f"    {detail}")
                print()
                
            except Exception as e:
                print(f"ERROR in {test_method.__name__}: {e}")
                all_results.append({
                    'test_name': test_method.__name__,
                    'passed': 0,
                    'failed': 1,
                    'error': str(e)
                })
                total_failed += 1
        
        # Final summary
        print("=" * 60)
        print("FINAL RESULTS")
        print("=" * 60)
        print(f"Total Tests Passed: {total_passed}")
        print(f"Total Tests Failed: {total_failed}")
        print(f"Success Rate: {(total_passed / (total_passed + total_failed) * 100):.1f}%")
        print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return {
            'summary': {
                'total_passed': total_passed,
                'total_failed': total_failed,
                'success_rate': total_passed / (total_passed + total_failed) * 100,
                'timestamp': datetime.now().isoformat()
            },
            'detailed_results': all_results
        }


async def main():
    """Main function to run the Dominican geocoding tests."""
    tester = DominicanGeocodingTester()
    
    try:
        results = await tester.run_all_tests()
        
        # Save results to file
        output_file = 'dominican_geocoding_test_results.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\nDetailed results saved to: {output_file}")
        
        # Exit with appropriate code
        if results['summary']['total_failed'] == 0:
            print("\n🎉 All tests passed!")
            sys.exit(0)
        else:
            print(f"\n⚠️  {results['summary']['total_failed']} tests failed.")
            sys.exit(1)
            
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())