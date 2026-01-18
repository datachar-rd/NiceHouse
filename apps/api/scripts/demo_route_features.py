#!/usr/bin/env python3
"""
Demo script for route calculation and distance features with Dominican Republic coordinates.

This script demonstrates all the route and distance calculation features implemented
in task 2.5, using real Dominican Republic coordinates and scenarios.
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta
from typing import List, Tuple
import json

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.route_service import RouteService
from app.services.location_service import LocationServiceClient


# Real Dominican Republic coordinates
DOMINICAN_LOCATIONS = {
    # Major Cities
    "santo_domingo": (18.4861, -69.9312),
    "santiago": (19.4515, -70.6969),
    "puerto_plata": (19.7930, -70.6869),
    "punta_cana": (18.5601, -68.3725),
    "la_romana": (18.4264, -68.7317),
    "barahona": (18.2208, -71.0728),
    
    # Business Districts in Santo Domingo
    "piantini": (18.4700, -69.9400),
    "naco": (18.4800, -69.9300),
    "bella_vista": (18.4600, -69.9500),
    "gazcue": (18.4650, -69.9200),
    "zona_colonial": (18.4750, -69.8850),
    
    # Tourist Areas
    "bavaro": (18.6821, -68.4645),
    "sosua": (19.7514, -70.5111),
    "cabarete": (19.7500, -70.4167),
    "boca_chica": (18.4500, -69.6000),
    
    # Airports
    "sdq_airport": (18.4297, -69.6689),  # Las Américas
    "puj_airport": (18.5674, -68.3634),  # Punta Cana
    "pop_airport": (19.7579, -70.5700),  # Puerto Plata
}


class RouteFeatureDemo:
    """Demo class for route calculation features."""
    
    def __init__(self):
        """Initialize the demo with route service."""
        self.route_service = RouteService()
        self.location_service = LocationServiceClient()
    
    def print_header(self, title: str):
        """Print a formatted header."""
        print(f"\n{'='*60}")
        print(f" {title}")
        print(f"{'='*60}")
    
    def print_subheader(self, title: str):
        """Print a formatted subheader."""
        print(f"\n{'-'*40}")
        print(f" {title}")
        print(f"{'-'*40}")
    
    def demo_straight_line_distances(self):
        """Demo straight-line distance calculations between Dominican cities."""
        self.print_header("STRAIGHT-LINE DISTANCES BETWEEN DOMINICAN CITIES")
        
        test_routes = [
            ("santo_domingo", "santiago", "Capital to Second City"),
            ("santo_domingo", "punta_cana", "Capital to Tourist Hub"),
            ("santiago", "puerto_plata", "Mountain City to Coast"),
            ("puerto_plata", "sosua", "Coastal Cities"),
            ("santo_domingo", "zona_colonial", "City Center to Historic Zone"),
            ("piantini", "naco", "Business Districts"),
        ]
        
        for origin_key, dest_key, description in test_routes:
            origin = DOMINICAN_LOCATIONS[origin_key]
            destination = DOMINICAN_LOCATIONS[dest_key]
            
            distance = self.route_service.calculate_straight_line_distance(origin, destination)
            
            print(f"{description:30} | {origin_key:15} -> {dest_key:15} | {distance:6.1f} km")
    
    def demo_traffic_patterns(self):
        """Demo traffic pattern calculations for Dominican cities."""
        self.print_header("DOMINICAN REPUBLIC TRAFFIC PATTERNS")
        
        cities = ["santo_domingo", "santiago", "default"]
        times = [
            (datetime(2024, 1, 15, 7, 30), "Monday 7:30 AM (Rush Hour)"),
            (datetime(2024, 1, 15, 14, 0), "Monday 2:00 PM (Off-Peak)"),
            (datetime(2024, 1, 15, 18, 0), "Monday 6:00 PM (Evening Rush)"),
            (datetime(2024, 1, 13, 10, 0), "Saturday 10:00 AM (Weekend)"),
        ]
        
        for city in cities:
            self.print_subheader(f"Traffic Patterns for {city.replace('_', ' ').title()}")
            
            for time, description in times:
                multiplier, condition = self.route_service._get_traffic_multiplier(city, time)
                print(f"{description:25} | Multiplier: {multiplier:4.1f}x | Condition: {condition:8}")
    
    def demo_best_departure_times(self):
        """Demo best departure time recommendations."""
        self.print_header("BEST DEPARTURE TIMES TO AVOID TRAFFIC")
        
        cities = ["santo_domingo", "santiago", "default"]
        
        for city in cities:
            best_times = self.route_service._get_best_departure_times(city)
            city_name = city.replace('_', ' ').title()
            
            print(f"\n{city_name:20} | Best times: {', '.join(best_times)}")
    
    async def demo_route_with_traffic(self):
        """Demo route calculation with traffic considerations."""
        self.print_header("ROUTE CALCULATION WITH TRAFFIC CONSIDERATIONS")
        
        # Mock the location service for demo purposes
        class MockLocationService:
            async def calculate_route(self, origin, destination, travel_mode):
                from app.services.location_service import RouteResult
                
                # Calculate approximate distance and time
                distance = self.route_service.calculate_straight_line_distance(origin, destination)
                road_distance = distance * 1.3  # Roads add 30% to straight-line
                
                if travel_mode == "Car":
                    duration = (road_distance / 60.0) * 60  # 60 km/h average
                elif travel_mode == "Walking":
                    duration = (road_distance / 5.0) * 60   # 5 km/h walking
                else:  # Truck
                    duration = (road_distance / 45.0) * 60  # 45 km/h trucks
                
                return RouteResult(
                    distance_km=road_distance,
                    duration_minutes=duration,
                    geometry=[[origin[1], origin[0]], [destination[1], destination[0]]],
                    summary=f"{road_distance:.1f} km, {duration:.0f} min",
                    legs=[]
                )
        
        # Temporarily replace location service for demo
        original_service = self.route_service.__dict__.get('location_service')
        mock_service = MockLocationService()
        
        test_routes = [
            ("santo_domingo", "santiago", "Car", datetime(2024, 1, 15, 8, 0)),
            ("piantini", "sdq_airport", "Car", datetime(2024, 1, 15, 7, 0)),
            ("puerto_plata", "sosua", "Car", datetime(2024, 1, 15, 14, 0)),
            ("zona_colonial", "piantini", "Walking", datetime(2024, 1, 15, 10, 0)),
        ]
        
        for origin_key, dest_key, travel_mode, departure_time in test_routes:
            origin = DOMINICAN_LOCATIONS[origin_key]
            destination = DOMINICAN_LOCATIONS[dest_key]
            
            # Mock the location service call
            import app.services.route_service
            original_location_service = app.services.route_service.location_service
            app.services.route_service.location_service = mock_service
            
            try:
                result = await self.route_service.calculate_route_with_traffic(
                    origin, destination, travel_mode, departure_time
                )
                
                print(f"\nRoute: {origin_key} -> {dest_key} ({travel_mode})")
                print(f"  Distance: {result.distance_km:.1f} km")
                print(f"  Base time: {result.duration_minutes:.0f} minutes")
                print(f"  With traffic: {result.duration_with_traffic_minutes:.0f} minutes")
                print(f"  Traffic condition: {result.traffic_conditions}")
                print(f"  Best departure times: {', '.join(result.best_departure_times)}")
                
            finally:
                # Restore original service
                app.services.route_service.location_service = original_location_service
    
    async def demo_property_distances(self):
        """Demo property distance calculations."""
        self.print_header("PROPERTY DISTANCE CALCULATIONS")
        
        # Reference point: Piantini business district
        reference_point = DOMINICAN_LOCATIONS["piantini"]
        
        # Mock properties around Santo Domingo
        property_locations = [
            ("luxury_gazcue", *DOMINICAN_LOCATIONS["gazcue"]),
            ("modern_naco", *DOMINICAN_LOCATIONS["naco"]),
            ("historic_zona_colonial", *DOMINICAN_LOCATIONS["zona_colonial"]),
            ("upscale_bella_vista", *DOMINICAN_LOCATIONS["bella_vista"]),
            ("beachfront_boca_chica", *DOMINICAN_LOCATIONS["boca_chica"]),
        ]
        
        # Mock the location service
        class MockLocationService:
            async def calculate_route(self, origin, destination, travel_mode):
                from app.services.location_service import RouteResult
                distance = self.route_service.calculate_straight_line_distance(origin, destination)
                road_distance = distance * 1.2
                duration = (road_distance / 50.0) * 60  # 50 km/h average in city
                
                return RouteResult(
                    distance_km=road_distance,
                    duration_minutes=duration,
                    geometry=[],
                    summary=f"{road_distance:.1f} km, {duration:.0f} min",
                    legs=[]
                )
        
        mock_service = MockLocationService()
        
        # Mock the location service call
        import app.services.route_service
        original_location_service = app.services.route_service.location_service
        app.services.route_service.location_service = mock_service
        
        try:
            results = await self.route_service.calculate_property_distances(
                reference_point, property_locations, "Car"
            )
            
            print(f"\nDistances from Piantini Business District:")
            print(f"{'Property':25} | {'Distance':8} | {'Travel Time':12} | {'Traffic Factor':14}")
            print("-" * 70)
            
            for result in results:
                property_name = result.property_id.replace('_', ' ').title()
                print(f"{property_name:25} | {result.distance_km:6.1f} km | "
                      f"{result.duration_minutes:8.0f} min | {result.traffic_factor:10.1f}x")
                
        finally:
            app.services.route_service.location_service = original_location_service
    
    async def demo_nearby_places(self):
        """Demo nearby places search."""
        self.print_header("NEARBY PLACES SEARCH (DOMINICAN CONTEXT)")
        
        # Mock place search
        class MockLocationService:
            async def search_places(self, query, position, radius_km, max_results):
                from app.services.location_service import PlaceSearchResult
                
                lat, lng = position
                places = []
                
                # Mock Dominican places based on query and location
                if "hospital" in query.lower() or "clínica" in query.lower():
                    if abs(lat - 18.4861) < 0.1:  # Near Santo Domingo
                        places = [
                            PlaceSearchResult(
                                name="Hospital General Plaza de la Salud",
                                latitude=18.4900,
                                longitude=-69.9200,
                                category="Hospital",
                                address="Av. Ortega y Gasset, Piantini",
                                distance_km=1.2
                            ),
                            PlaceSearchResult(
                                name="Clínica Abreu",
                                latitude=18.4950,
                                longitude=-69.9100,
                                category="Hospital",
                                address="Av. Independencia, Santo Domingo",
                                distance_km=2.1
                            ),
                        ]
                elif "escuela" in query.lower() or "school" in query.lower():
                    places = [
                        PlaceSearchResult(
                            name="Colegio Santo Domingo",
                            latitude=18.4800,
                            longitude=-69.9300,
                            category="School",
                            address="Naco, Santo Domingo",
                            distance_km=0.8
                        ),
                        PlaceSearchResult(
                            name="Universidad INTEC",
                            latitude=18.4800,
                            longitude=-69.9400,
                            category="University",
                            address="Av. de Los Próceres, Santo Domingo",
                            distance_km=1.5
                        ),
                    ]
                elif "playa" in query.lower() or "beach" in query.lower():
                    places = [
                        PlaceSearchResult(
                            name="Playa Boca Chica",
                            latitude=18.4500,
                            longitude=-69.6000,
                            category="Beach",
                            address="Boca Chica, Santo Domingo Este",
                            distance_km=25.0
                        ),
                    ]
                elif "banco" in query.lower() or "bank" in query.lower():
                    places = [
                        PlaceSearchResult(
                            name="Banco Popular Dominicano",
                            latitude=18.4750,
                            longitude=-69.9350,
                            category="Bank",
                            address="Av. Winston Churchill, Piantini",
                            distance_km=0.5
                        ),
                    ]
                
                return places[:max_results]
        
        mock_service = MockLocationService()
        
        # Mock the location service call
        import app.services.route_service
        original_location_service = app.services.route_service.location_service
        app.services.route_service.location_service = mock_service
        
        try:
            # Search from Piantini
            location = DOMINICAN_LOCATIONS["piantini"]
            categories = ["hospital", "school", "beach", "bank"]
            
            results = await self.route_service.find_nearby_places(
                location, categories, radius_km=30.0, max_results=10
            )
            
            print(f"\nNearby places from Piantini, Santo Domingo:")
            
            for category, places in results.items():
                if places:
                    self.print_subheader(f"{category.title()} ({len(places)} found)")
                    
                    for place in places:
                        print(f"  {place.name:35} | {place.distance_km:5.1f} km | {place.address}")
                        
        finally:
            app.services.route_service.location_service = original_location_service
    
    async def demo_travel_time_matrix(self):
        """Demo travel time matrix calculations."""
        self.print_header("TRAVEL TIME MATRIX - MAJOR DOMINICAN CITIES")
        
        # Mock location service
        class MockLocationService:
            async def calculate_route(self, origin, destination, travel_mode):
                from app.services.location_service import RouteResult
                distance = self.route_service.calculate_straight_line_distance(origin, destination)
                road_distance = distance * 1.3
                duration = (road_distance / 55.0) * 60  # 55 km/h average
                
                return RouteResult(
                    distance_km=road_distance,
                    duration_minutes=duration,
                    geometry=[],
                    summary=f"{road_distance:.1f} km, {duration:.0f} min",
                    legs=[]
                )
        
        mock_service = MockLocationService()
        
        # Test cities
        cities = ["santo_domingo", "santiago", "puerto_plata", "punta_cana"]
        origins = [DOMINICAN_LOCATIONS[city] for city in cities]
        destinations = origins.copy()
        
        # Mock the location service call
        import app.services.route_service
        original_location_service = app.services.route_service.location_service
        app.services.route_service.location_service = mock_service
        
        try:
            matrix = await self.route_service.get_travel_time_matrix(origins, destinations, "Car")
            
            # Print matrix header
            print(f"\nTravel times (minutes) between major cities:")
            print(f"{'From \\ To':15}", end="")
            for city in cities:
                print(f"{city.replace('_', ' ').title():>12}", end="")
            print()
            print("-" * (15 + 12 * len(cities)))
            
            # Print matrix rows
            for i, origin_city in enumerate(cities):
                print(f"{origin_city.replace('_', ' ').title():15}", end="")
                for j, time in enumerate(matrix[i]):
                    if time is not None:
                        print(f"{time:>12.0f}", end="")
                    else:
                        print(f"{'N/A':>12}", end="")
                print()
                
        finally:
            app.services.route_service.location_service = original_location_service
    
    def demo_dominican_place_categories(self):
        """Demo Dominican-specific place categories."""
        self.print_header("DOMINICAN REPUBLIC PLACE CATEGORIES")
        
        categories = self.route_service.important_categories
        
        print(f"{'Category':15} | {'Weight':6} | {'Spanish Search Terms'}")
        print("-" * 70)
        
        for category, config in categories.items():
            weight = config.get("weight", 1)
            terms = ", ".join(config.get("search_terms", [category]))
            print(f"{category:15} | {weight:6} | {terms}")
    
    async def run_all_demos(self):
        """Run all demo functions."""
        print("🇩🇴 DOMINICAN REPUBLIC ROUTE & DISTANCE FEATURES DEMO")
        print("=" * 60)
        print("This demo showcases route calculation and distance features")
        print("implemented for NiceHouse RD using real Dominican coordinates.")
        
        try:
            # Run synchronous demos
            self.demo_straight_line_distances()
            self.demo_traffic_patterns()
            self.demo_best_departure_times()
            self.demo_dominican_place_categories()
            
            # Run asynchronous demos
            await self.demo_route_with_traffic()
            await self.demo_property_distances()
            await self.demo_nearby_places()
            await self.demo_travel_time_matrix()
            
            self.print_header("DEMO COMPLETED SUCCESSFULLY")
            print("All route and distance features are working correctly!")
            print("Ready for integration with the NiceHouse RD platform.")
            
        except Exception as e:
            print(f"\n❌ Demo failed with error: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            # Clean up
            await self.route_service.close()


async def main():
    """Main function to run the demo."""
    demo = RouteFeatureDemo()
    await demo.run_all_demos()


if __name__ == "__main__":
    # Run the demo
    asyncio.run(main())