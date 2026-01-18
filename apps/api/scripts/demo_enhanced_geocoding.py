#!/usr/bin/env python3
"""
Demonstration script for enhanced Dominican Republic geocoding features.
This script showcases the improvements made to the geocoding API.
"""

import asyncio
import sys
import os
import json
from typing import Dict, Any, List
from datetime import datetime

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.location_service import LocationServiceClient, GeocodeResult, GeocodingError


class EnhancedGeocodingDemo:
    """Demonstration of enhanced geocoding features."""
    
    def __init__(self):
        self.client = LocationServiceClient()
    
    def print_section_header(self, title: str):
        """Print a formatted section header."""
        print("\n" + "=" * 60)
        print(f" {title}")
        print("=" * 60)
    
    def print_subsection_header(self, title: str):
        """Print a formatted subsection header."""
        print(f"\n--- {title} ---")
    
    def demo_address_validation(self):
        """Demonstrate Dominican address validation."""
        self.print_section_header("DOMINICAN ADDRESS VALIDATION")
        
        print("This feature validates whether an address appears to be Dominican")
        print("using enhanced keyword matching and pattern recognition.\n")
        
        test_addresses = [
            # Valid Dominican addresses
            ("Santo Domingo, República Dominicana", True),
            ("Zona Colonial, Santo Domingo, RD", True),
            ("Piantini, Santo Domingo, República Dominicana", True),
            ("Calle El Conde, Santo Domingo", True),
            ("Punta Cana, La Altagracia, RD", True),
            ("Sector Los Ríos, Santo Domingo Este", True),
            ("Urbanización Real, Autopista San Isidro", True),
            
            # Invalid addresses
            ("Miami, Florida, USA", False),
            ("Caracas, Venezuela", False),
            ("123 Main Street", False),
        ]
        
        print("Testing address validation:")
        for address, expected in test_addresses:
            is_valid = self.client._validate_dominican_address(address)
            status = "✓" if is_valid == expected else "✗"
            result = "VALID" if is_valid else "INVALID"
            print(f"  {status} '{address}' → {result}")
    
    def demo_coordinate_validation(self):
        """Demonstrate coordinate bounds validation."""
        self.print_section_header("COORDINATE BOUNDS VALIDATION")
        
        print("This feature validates that coordinates are within Dominican Republic bounds.")
        print("DR bounds: lat 17.5-19.9, lng -72.0 to -68.3\n")
        
        test_coordinates = [
            # Valid DR coordinates
            ((18.4861, -69.9312), "Santo Domingo", True),
            ((19.4515, -70.6969), "Santiago", True),
            ((19.7930, -70.6869), "Puerto Plata", True),
            ((18.5601, -68.3725), "Punta Cana", True),
            
            # Invalid coordinates
            ((25.7617, -80.1918), "Miami, USA", False),
            ((18.2208, -66.5901), "San Juan, PR", False),
            ((10.4806, -66.9036), "Caracas, Venezuela", False),
        ]
        
        print("Testing coordinate validation:")
        for (lat, lng), location, expected in test_coordinates:
            is_valid = self.client._is_in_dominican_republic(lat, lng)
            status = "✓" if is_valid == expected else "✗"
            result = "WITHIN DR" if is_valid else "OUTSIDE DR"
            print(f"  {status} ({lat}, {lng}) {location} → {result}")
    
    def demo_address_normalization(self):
        """Demonstrate address normalization for caching."""
        self.print_section_header("ADDRESS NORMALIZATION FOR CACHING")
        
        print("This feature normalizes addresses to improve cache hit rates")
        print("by handling variations in capitalization, spacing, and synonyms.\n")
        
        test_cases = [
            "Santo Domingo, República Dominicana",
            "SANTO DOMINGO, REPUBLICA DOMINICANA",
            "santo domingo,   república dominicana",
            "Santo Domingo de Guzmán, RD",
            "Santiago de los Caballeros, Dominican Republic",
            "SANTIAGO DE LOS CABALLEROS, RD",
            "Puerto   Plata,   Dominican Republic",
            "San Pedro de Macorís, República Dominicana"
        ]
        
        print("Address normalization examples:")
        for address in test_cases:
            normalized = self.client._normalize_address_for_cache(address)
            print(f"  '{address}'")
            print(f"  → '{normalized}'\n")
    
    def demo_cache_ttl_logic(self):
        """Demonstrate cache TTL logic based on confidence."""
        self.print_section_header("INTELLIGENT CACHE TTL")
        
        print("Cache TTL (Time To Live) varies based on geocoding result confidence:")
        print("- High confidence (≥0.9): 2 hours")
        print("- Medium confidence (≥0.7): 1 hour") 
        print("- Low confidence (<0.7): 30 minutes\n")
        
        confidence_levels = [0.95, 0.85, 0.75, 0.65, 0.45, 0.25]
        
        print("Cache TTL examples:")
        for confidence in confidence_levels:
            result = GeocodeResult(
                address="Test Address",
                latitude=18.4861,
                longitude=-69.9312,
                confidence=confidence,
                country='DO'
            )
            
            ttl = self.client._get_cache_ttl_for_result(result)
            ttl_hours = ttl / 3600
            
            if confidence >= 0.9:
                category = "High"
            elif confidence >= 0.7:
                category = "Medium"
            else:
                category = "Low"
            
            print(f"  Confidence {confidence:.2f} ({category}) → {ttl}s ({ttl_hours:.1f} hours)")
    
    def demo_dominican_address_formatting(self):
        """Demonstrate Dominican address formatting."""
        self.print_section_header("DOMINICAN ADDRESS FORMATTING")
        
        print("This feature formats addresses in Dominican Republic style")
        print("with proper component ordering and country identification.\n")
        
        test_places = [
            {
                'Street': 'Calle El Conde',
                'AddressNumber': '123',
                'Municipality': 'Santo Domingo',
                'Region': 'Distrito Nacional'
            },
            {
                'Street': 'Avenida Winston Churchill',
                'Municipality': 'Santo Domingo',
                'Region': 'Distrito Nacional'
            },
            {
                'Municipality': 'Santiago',
                'Region': 'Santiago'
            },
            {
                'Street': 'Malecón',
                'Municipality': 'Puerto Plata',
                'Region': 'Puerto Plata'
            }
        ]
        
        print("Address formatting examples:")
        for i, place in enumerate(test_places, 1):
            formatted = self.client._format_dominican_address(place)
            print(f"  Example {i}:")
            print(f"    Input: {place}")
            print(f"    Formatted: '{formatted}'\n")
    
    def demo_distance_calculations(self):
        """Demonstrate distance calculations between Dominican cities."""
        self.print_section_header("DISTANCE CALCULATIONS")
        
        print("Accurate distance calculations between Dominican cities")
        print("using the Haversine formula for great-circle distances.\n")
        
        cities = {
            'Santo Domingo': (18.4861, -69.9312),
            'Santiago': (19.4515, -70.6969),
            'Puerto Plata': (19.7930, -70.6869),
            'Punta Cana': (18.5601, -68.3725),
            'Samaná': (19.2044, -69.3365)
        }
        
        city_pairs = [
            ('Santo Domingo', 'Santiago'),
            ('Santo Domingo', 'Puerto Plata'),
            ('Santo Domingo', 'Punta Cana'),
            ('Santiago', 'Puerto Plata'),
            ('Puerto Plata', 'Samaná')
        ]
        
        print("Distance calculations between major cities:")
        for city1, city2 in city_pairs:
            lat1, lng1 = cities[city1]
            lat2, lng2 = cities[city2]
            
            distance = self.client._calculate_distance(lat1, lng1, lat2, lng2)
            print(f"  {city1} ↔ {city2}: {distance:.1f} km")
    
    def demo_result_selection_logic(self):
        """Demonstrate result selection logic for multiple geocoding results."""
        self.print_section_header("INTELLIGENT RESULT SELECTION")
        
        print("When multiple geocoding results are returned, the system")
        print("intelligently selects the best result based on:")
        print("- Dominican Republic location preference")
        print("- Administrative division quality")
        print("- Address completeness")
        print("- Original relevance score\n")
        
        # Simulate multiple results scenario
        mock_results = [
            {
                'Place': {
                    'Label': 'Santiago, Chile',
                    'Geometry': {'Point': [-70.6693, -33.4489]},
                    'Municipality': 'Santiago'
                },
                'Relevance': 0.90
            },
            {
                'Place': {
                    'Label': 'Santiago de los Caballeros, República Dominicana',
                    'Geometry': {'Point': [-70.6969, 19.4515]},
                    'Municipality': 'Santiago de los Caballeros',
                    'Region': 'Santiago',
                    'Street': 'Calle del Sol'
                },
                'Relevance': 0.85
            },
            {
                'Place': {
                    'Label': 'Santiago, Dominican Republic',
                    'Geometry': {'Point': [-70.6969, 19.4515]},
                    'Municipality': 'Santiago',
                    'Region': 'Santiago'
                },
                'Relevance': 0.80
            }
        ]
        
        print("Example: Searching for 'Santiago'")
        print("\nAvailable results:")
        for i, result in enumerate(mock_results, 1):
            place = result['Place']
            lat, lng = place['Geometry']['Point'][1], place['Geometry']['Point'][0]
            is_dr = self.client._is_in_dominican_republic(lat, lng)
            dr_status = "✓ DR" if is_dr else "✗ Non-DR"
            
            print(f"  {i}. {place['Label']} (relevance: {result['Relevance']}) {dr_status}")
            if place.get('Street'):
                print(f"     Street info: {place['Street']}")
        
        # Select best result
        best_result = self.client._select_best_dominican_result(mock_results, "Santiago")
        print(f"\nSelected result: {best_result['Place']['Label']}")
        print("Reason: Dominican location + detailed address information")
    
    async def run_demo(self):
        """Run the complete demonstration."""
        print("🇩🇴 ENHANCED DOMINICAN REPUBLIC GEOCODING DEMONSTRATION")
        print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Run all demonstrations
        self.demo_address_validation()
        self.demo_coordinate_validation()
        self.demo_address_normalization()
        self.demo_cache_ttl_logic()
        self.demo_dominican_address_formatting()
        self.demo_distance_calculations()
        self.demo_result_selection_logic()
        
        # Summary
        self.print_section_header("SUMMARY OF ENHANCEMENTS")
        print("The enhanced geocoding system provides:")
        print("✓ Improved Dominican address validation with 40+ location keywords")
        print("✓ Intelligent caching with confidence-based TTL")
        print("✓ Address normalization for better cache hit rates")
        print("✓ Dominican-specific address formatting")
        print("✓ Accurate distance calculations between DR cities")
        print("✓ Smart result selection for multiple geocoding matches")
        print("✓ Enhanced error handling and fallback mechanisms")
        print("✓ Performance optimizations for frequent requests")
        print("\nThese improvements ensure accurate, fast, and reliable")
        print("geocoding specifically optimized for Dominican Republic addresses.")


async def main():
    """Main function to run the demonstration."""
    demo = EnhancedGeocodingDemo()
    
    try:
        await demo.run_demo()
        print(f"\n🎉 Demonstration completed successfully!")
        
    except Exception as e:
        print(f"ERROR during demonstration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())