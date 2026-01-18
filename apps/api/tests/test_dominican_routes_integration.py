"""Integration tests for route calculation with real Dominican Republic coordinates."""

import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.location_service import PlaceSearchResult, RouteResult
from app.services.route_service import (
    NearbyPlace,
    PropertyDistanceInfo,
    RouteService,
    RouteServiceError,
    RouteWithTraffic,
)


@pytest.mark.integration
class TestDominicanRouteIntegration:
    """Integration tests with real Dominican Republic coordinates and scenarios."""

    # Real Dominican Republic coordinates for major cities and landmarks
    DOMINICAN_LOCATIONS = {
        # Major Cities
        "santo_domingo": (18.4861, -69.9312),
        "santiago": (19.4515, -70.6969),
        "puerto_plata": (19.7930, -70.6869),
        "la_romana": (18.4264, -68.7317),
        "san_pedro_macoris": (18.4539, -69.3087),
        "barahona": (18.2208, -71.0728),
        "higuey": (18.6151, -68.7098),
        "moca": (19.3933, -70.5256),
        "bonao": (19.0833, -70.4167),
        "azua": (18.4539, -70.7348),
        # Tourist Areas
        "punta_cana": (18.5601, -68.3725),
        "bavaro": (18.6821, -68.4645),
        "cap_cana": (18.5167, -68.3167),
        "sosua": (19.7514, -70.5111),
        "cabarete": (19.7500, -70.4167),
        "las_terrenas": (19.3167, -69.5333),
        "samana": (19.2044, -69.3365),
        "jarabacoa": (19.1167, -70.6333),
        "constanza": (18.9167, -70.7500),
        "boca_chica": (18.4500, -69.6000),
        # Business Districts
        "piantini": (18.4700, -69.9400),
        "naco": (18.4800, -69.9300),
        "bella_vista": (18.4600, -69.9500),
        "gazcue": (18.4650, -69.9200),
        "zona_colonial": (18.4750, -69.8850),
        # Airports
        "sdq_airport": (18.4297, -69.6689),  # Las Américas
        "puj_airport": (18.5674, -68.3634),  # Punta Cana
        "pop_airport": (19.7579, -70.5700),  # Puerto Plata
        "sdc_airport": (19.4067, -70.6047),  # Santiago
        # Ports
        "santo_domingo_port": (18.4667, -69.8833),
        "haina_port": (18.4167, -70.0167),
        "puerto_plata_port": (19.8000, -70.6833),
        "la_romana_port": (18.4333, -68.9667),
        # Universities
        "uasd": (18.4861, -69.9312),  # Universidad Autónoma
        "pucmm_santiago": (19.4500, -70.7000),  # PUCMM Santiago
        "intec": (18.4800, -69.9400),  # INTEC
        "unphu": (18.4900, -69.9200),  # UNPHU
        # Hospitals
        "plaza_salud": (18.4900, -69.9200),
        "clinica_abreu": (18.4950, -69.9100),
        "hospital_salvador_gautier": (18.4800, -69.9000),
        "centro_medico_ucm": (19.4600, -70.6900),
        # Shopping Centers
        "agora_mall": (18.4700, -69.9400),
        "blue_mall": (18.4600, -69.9500),
        "sambil": (18.4800, -69.9300),
        "bella_terra_mall": (19.4400, -70.7100),
        # Beaches
        "playa_boca_chica": (18.4500, -69.6000),
        "playa_juan_dolio": (18.4167, -69.4167),
        "playa_bavaro": (18.6821, -68.4645),
        "playa_dorada": (19.7667, -70.6833),
        "playa_cofresí": (19.8167, -70.6500),
    }

    @pytest.fixture
    def route_service(self):
        """Create a RouteService instance for testing."""
        return RouteService()

    @pytest.fixture
    def mock_location_service(self):
        """Mock location service with realistic Dominican responses."""
        with patch("app.services.route_service.location_service") as mock_service:
            yield mock_service

    def test_major_city_distances(self, route_service):
        """Test straight-line distances between major Dominican cities."""
        test_cases = [
            # (origin, destination, expected_km, tolerance)
            ("santo_domingo", "santiago", 155, 15),
            ("santo_domingo", "puerto_plata", 220, 20),
            ("santo_domingo", "punta_cana", 180, 20),
            ("santo_domingo", "la_romana", 110, 15),
            ("santiago", "puerto_plata", 65, 10),
            ("puerto_plata", "sosua", 25, 5),
            ("punta_cana", "bavaro", 15, 5),
            ("santo_domingo", "boca_chica", 30, 5),
        ]

        for origin_key, dest_key, expected_km, tolerance in test_cases:
            origin = self.DOMINICAN_LOCATIONS[origin_key]
            destination = self.DOMINICAN_LOCATIONS[dest_key]

            distance = route_service.calculate_straight_line_distance(
                origin, destination
            )

            assert (
                abs(distance - expected_km) <= tolerance
            ), f"Distance {origin_key} -> {dest_key}: expected {expected_km}±{tolerance}km, got {distance:.1f}km"

    def test_traffic_patterns_dominican_cities(self, route_service):
        """Test traffic patterns for real Dominican cities."""
        # Test Santo Domingo (highest traffic)
        sd_coords = self.DOMINICAN_LOCATIONS["santo_domingo"]
        piantini_coords = self.DOMINICAN_LOCATIONS["piantini"]

        city = route_service._determine_city(sd_coords, piantini_coords)
        assert city == "santo_domingo"

        # Rush hour traffic
        rush_hour = datetime(2024, 1, 15, 8, 0)  # Monday 8 AM
        multiplier, condition = route_service._get_traffic_multiplier(
            "santo_domingo", rush_hour
        )
        assert multiplier >= 1.5  # Heavy traffic in Santo Domingo
        assert condition == "heavy"

        # Test Santiago (moderate traffic)
        santiago_coords = self.DOMINICAN_LOCATIONS["santiago"]
        moca_coords = self.DOMINICAN_LOCATIONS["moca"]

        city = route_service._determine_city(santiago_coords, moca_coords)
        assert city == "santiago"

        multiplier, condition = route_service._get_traffic_multiplier(
            "santiago", rush_hour
        )
        assert 1.3 <= multiplier <= 1.8  # Moderate to heavy traffic

        # Test smaller city (light traffic)
        puerto_plata_coords = self.DOMINICAN_LOCATIONS["puerto_plata"]
        sosua_coords = self.DOMINICAN_LOCATIONS["sosua"]

        city = route_service._determine_city(puerto_plata_coords, sosua_coords)
        assert city == "default"

        multiplier, condition = route_service._get_traffic_multiplier(
            "default", rush_hour
        )
        assert multiplier <= 1.6  # Lower traffic in smaller cities

    @pytest.mark.asyncio
    async def test_route_calculation_major_routes(
        self, route_service, mock_location_service
    ):
        """Test route calculation for major Dominican routes."""

        # Mock realistic route responses
        def mock_route_response(origin, destination, travel_mode):
            # Calculate approximate distance and time based on real data
            distance = route_service.calculate_straight_line_distance(
                origin, destination
            )
            # Assume roads add 30% to straight-line distance
            road_distance = distance * 1.3
            # Assume average speed of 60 km/h for cars, 5 km/h for walking
            if travel_mode == "Car":
                duration = (road_distance / 60.0) * 60  # minutes
            elif travel_mode == "Walking":
                duration = (road_distance / 5.0) * 60  # minutes
            else:  # Truck
                duration = (road_distance / 45.0) * 60  # minutes

            return RouteResult(
                distance_km=road_distance,
                duration_minutes=duration,
                geometry=[[origin[1], origin[0]], [destination[1], destination[0]]],
                summary=f"{road_distance:.1f} km, {duration:.0f} min",
                legs=[],
            )

        mock_location_service.calculate_route.side_effect = mock_route_response

        # Test major routes
        test_routes = [
            ("santo_domingo", "santiago", "Car"),
            ("santo_domingo", "punta_cana", "Car"),
            ("santiago", "puerto_plata", "Car"),
            ("puerto_plata", "sosua", "Car"),
            ("santo_domingo", "zona_colonial", "Walking"),
        ]

        for origin_key, dest_key, travel_mode in test_routes:
            origin = self.DOMINICAN_LOCATIONS[origin_key]
            destination = self.DOMINICAN_LOCATIONS[dest_key]

            result = await route_service.calculate_route_with_traffic(
                origin, destination, travel_mode
            )

            assert isinstance(result, RouteWithTraffic)
            assert result.distance_km > 0
            assert result.duration_minutes > 0
            assert result.duration_with_traffic_minutes >= result.duration_minutes
            assert result.traffic_conditions in ["light", "moderate", "heavy"]
            assert len(result.best_departure_times) > 0

    @pytest.mark.asyncio
    async def test_property_distance_calculation_realistic(
        self, route_service, mock_location_service
    ):
        """Test property distance calculation with realistic Dominican scenarios."""

        # Mock route calculation
        def mock_route_response(origin, destination, travel_mode):
            distance = route_service.calculate_straight_line_distance(
                origin, destination
            )
            road_distance = distance * 1.2  # Roads add 20% to distance
            duration = (road_distance / 50.0) * 60  # 50 km/h average

            return RouteResult(
                distance_km=road_distance,
                duration_minutes=duration,
                geometry=[],
                summary=f"{road_distance:.1f} km, {duration:.0f} min",
                legs=[],
            )

        mock_location_service.calculate_route.side_effect = mock_route_response

        # Reference point: Piantini (business district)
        reference_point = self.DOMINICAN_LOCATIONS["piantini"]

        # Properties in different areas of Santo Domingo
        property_locations = [
            ("prop_gazcue", *self.DOMINICAN_LOCATIONS["gazcue"]),
            ("prop_naco", *self.DOMINICAN_LOCATIONS["naco"]),
            ("prop_bella_vista", *self.DOMINICAN_LOCATIONS["bella_vista"]),
            ("prop_zona_colonial", *self.DOMINICAN_LOCATIONS["zona_colonial"]),
            ("prop_boca_chica", *self.DOMINICAN_LOCATIONS["boca_chica"]),
        ]

        results = await route_service.calculate_property_distances(
            reference_point, property_locations, "Car"
        )

        assert len(results) == 5
        assert all(isinstance(result, PropertyDistanceInfo) for result in results)

        # Results should be sorted by distance
        distances = [result.distance_km for result in results]
        assert distances == sorted(distances)

        # Closest should be nearby neighborhoods
        closest_properties = [result.property_id for result in results[:3]]
        assert "prop_gazcue" in closest_properties or "prop_naco" in closest_properties

        # Farthest should be Boca Chica (beach area)
        assert results[-1].property_id == "prop_boca_chica"

    @pytest.mark.asyncio
    async def test_nearby_places_dominican_context(
        self, route_service, mock_location_service
    ):
        """Test nearby places search with Dominican-specific locations."""

        # Mock place search responses with Dominican places
        def mock_place_search(query, position, radius_km, max_results):
            lat, lng = position
            places = []

            if "hospital" in query.lower() or "clínica" in query.lower():
                if abs(lat - 18.4861) < 0.1:  # Near Santo Domingo
                    places = [
                        PlaceSearchResult(
                            name="Hospital General Plaza de la Salud",
                            latitude=18.4900,
                            longitude=-69.9200,
                            category="Hospital",
                            address="Av. Ortega y Gasset, Piantini",
                            distance_km=1.2,
                        ),
                        PlaceSearchResult(
                            name="Clínica Abreu",
                            latitude=18.4950,
                            longitude=-69.9100,
                            category="Hospital",
                            address="Av. Independencia, Santo Domingo",
                            distance_km=2.1,
                        ),
                    ]
            elif "escuela" in query.lower() or "school" in query.lower():
                if abs(lat - 18.4861) < 0.1:  # Near Santo Domingo
                    places = [
                        PlaceSearchResult(
                            name="Colegio Santo Domingo",
                            latitude=18.4800,
                            longitude=-69.9300,
                            category="School",
                            address="Naco, Santo Domingo",
                            distance_km=0.8,
                        )
                    ]
            elif "playa" in query.lower() or "beach" in query.lower():
                places = [
                    PlaceSearchResult(
                        name="Playa Boca Chica",
                        latitude=18.4500,
                        longitude=-69.6000,
                        category="Beach",
                        address="Boca Chica, Santo Domingo Este",
                        distance_km=25.0,
                    )
                ]

            return places[:max_results]

        mock_location_service.search_places.side_effect = mock_place_search

        # Test from Piantini (business district)
        location = self.DOMINICAN_LOCATIONS["piantini"]
        categories = ["hospital", "school", "beach"]

        results = await route_service.find_nearby_places(
            location, categories, radius_km=30.0, max_results=20
        )

        assert isinstance(results, dict)
        assert "hospital" in results
        assert "school" in results
        assert "beach" in results

        # Check hospital results
        hospitals = results["hospital"]
        assert len(hospitals) > 0
        hospital_names = [h.name for h in hospitals]
        assert any("Plaza de la Salud" in name for name in hospital_names)
        assert any("Clínica Abreu" in name for name in hospital_names)

        # Check that distances are reasonable for Santo Domingo area
        for hospital in hospitals:
            assert hospital.distance_km < 10.0  # Should be within 10km in the city

    @pytest.mark.asyncio
    async def test_travel_time_matrix_dominican_cities(
        self, route_service, mock_location_service
    ):
        """Test travel time matrix for Dominican cities."""

        # Mock route calculation
        def mock_route_response(origin, destination, travel_mode):
            distance = route_service.calculate_straight_line_distance(
                origin, destination
            )
            road_distance = distance * 1.3
            duration = (road_distance / 55.0) * 60  # 55 km/h average

            return RouteResult(
                distance_km=road_distance,
                duration_minutes=duration,
                geometry=[],
                summary=f"{road_distance:.1f} km, {duration:.0f} min",
                legs=[],
            )

        mock_location_service.calculate_route.side_effect = mock_route_response

        # Test matrix for major cities
        origins = [
            self.DOMINICAN_LOCATIONS["santo_domingo"],
            self.DOMINICAN_LOCATIONS["santiago"],
        ]

        destinations = [
            self.DOMINICAN_LOCATIONS["puerto_plata"],
            self.DOMINICAN_LOCATIONS["punta_cana"],
            self.DOMINICAN_LOCATIONS["la_romana"],
        ]

        matrix = await route_service.get_travel_time_matrix(
            origins, destinations, "Car"
        )

        assert len(matrix) == 2  # 2 origins
        assert all(len(row) == 3 for row in matrix)  # 3 destinations each

        # All times should be positive and reasonable
        for row in matrix:
            for time in row:
                assert time is not None
                assert time > 0
                assert time < 600  # Less than 10 hours (reasonable for DR)

        # Santo Domingo to Puerto Plata should be longer than Santiago to Puerto Plata
        sd_to_pp = matrix[0][0]  # Santo Domingo to Puerto Plata
        santiago_to_pp = matrix[1][0]  # Santiago to Puerto Plata
        assert sd_to_pp > santiago_to_pp

    def test_dominican_place_categories_completeness(self, route_service):
        """Test that Dominican place categories are comprehensive."""
        categories = route_service.important_categories

        # Essential categories for Dominican Republic
        essential_categories = [
            "hospital",
            "school",
            "bank",
            "supermarket",
            "pharmacy",
            "gas_station",
            "beach",
            "mall",
            "restaurant",
            "church",
        ]

        for category in essential_categories:
            assert category in categories, f"Missing essential category: {category}"

        # Check Spanish search terms
        spanish_terms_check = {
            "hospital": ["hospital", "clínica", "centro médico"],
            "school": ["escuela", "colegio", "universidad"],
            "bank": ["banco", "cajero", "atm"],
            "supermarket": ["supermercado", "colmado", "mercado"],
            "pharmacy": ["farmacia", "botica"],
            "beach": ["playa", "costa", "malecón"],
            "church": ["iglesia", "catedral", "templo"],
        }

        for category, expected_terms in spanish_terms_check.items():
            if category in categories:
                search_terms = categories[category]["search_terms"]
                for term in expected_terms:
                    assert (
                        term in search_terms
                    ), f"Missing Spanish term '{term}' in {category}"

    def test_coordinate_validation_dominican_bounds(self, route_service):
        """Test coordinate validation for Dominican Republic bounds."""
        # Valid Dominican coordinates
        valid_coords = [
            self.DOMINICAN_LOCATIONS["santo_domingo"],
            self.DOMINICAN_LOCATIONS["santiago"],
            self.DOMINICAN_LOCATIONS["punta_cana"],
            self.DOMINICAN_LOCATIONS["puerto_plata"],
            self.DOMINICAN_LOCATIONS["barahona"],
        ]

        for lat, lng in valid_coords:
            # Should not raise exceptions and should be recognized as Dominican
            city = route_service._determine_city((lat, lng), (lat + 0.01, lng + 0.01))
            assert city in ["santo_domingo", "santiago", "default"]

        # Invalid coordinates (outside Dominican Republic)
        invalid_coords = [
            (25.7617, -80.1918),  # Miami
            (18.2208, -66.5901),  # San Juan, PR
            (23.1136, -82.3666),  # Havana
            (10.4806, -66.9036),  # Caracas
        ]

        for lat, lng in invalid_coords:
            # These should be handled gracefully but not recognized as major Dominican cities
            city = route_service._determine_city((lat, lng), (lat + 0.01, lng + 0.01))
            # Should default to "default" since they're not in Dominican major city bounds
            assert city == "default"

    def test_realistic_traffic_scenarios(self, route_service):
        """Test realistic traffic scenarios for Dominican Republic."""
        # Monday morning rush hour in Santo Domingo
        monday_8am = datetime(2024, 1, 15, 8, 0)
        multiplier, condition = route_service._get_traffic_multiplier(
            "santo_domingo", monday_8am
        )
        assert multiplier >= 1.5  # Heavy traffic expected
        assert condition == "heavy"

        # Friday evening rush hour in Santiago
        friday_6pm = datetime(2024, 1, 19, 18, 0)
        multiplier, condition = route_service._get_traffic_multiplier(
            "santiago", friday_6pm
        )
        assert multiplier >= 1.3  # Moderate to heavy traffic
        assert condition in ["moderate", "heavy"]

        # Sunday morning (light traffic)
        sunday_10am = datetime(2024, 1, 21, 10, 0)
        multiplier, condition = route_service._get_traffic_multiplier(
            "santo_domingo", sunday_10am
        )
        assert multiplier <= 1.2  # Light traffic on weekends
        assert condition == "light"

        # Late night (minimal traffic)
        tuesday_2am = datetime(2024, 1, 16, 2, 0)
        multiplier, condition = route_service._get_traffic_multiplier(
            "santo_domingo", tuesday_2am
        )
        assert multiplier <= 1.1  # Very light traffic at night
        assert condition == "light"

    def test_best_departure_times_dominican_context(self, route_service):
        """Test that best departure times make sense for Dominican Republic."""
        cities = ["santo_domingo", "santiago", "default"]

        for city in cities:
            best_times = route_service._get_best_departure_times(city)

            # Should have multiple options
            assert len(best_times) >= 2

            # Should include early morning (before 7 AM)
            early_times = [time for time in best_times if time < "07:00"]
            assert len(early_times) > 0

            # Should avoid typical Dominican rush hours
            rush_hours = ["07:", "08:", "17:", "18:", "19:"]
            for time in best_times:
                assert not any(
                    rush in time for rush in rush_hours
                ), f"Best departure time {time} conflicts with rush hour"

            # Should be realistic times (not too early or too late)
            for time in best_times:
                hour = int(time.split(":")[0])
                assert 5 <= hour <= 22, f"Unrealistic departure time: {time}"


@pytest.mark.integration
class TestDominicanRoutePerformance:
    """Performance tests for Dominican route calculations."""

    @pytest.fixture
    def route_service(self):
        return RouteService()

    @pytest.fixture
    def mock_location_service(self):
        with patch("app.services.route_service.location_service") as mock_service:
            # Mock fast responses
            mock_service.calculate_route.return_value = RouteResult(
                distance_km=10.0,
                duration_minutes=20.0,
                geometry=[],
                summary="10 km, 20 min",
                legs=[],
            )
            yield mock_service

    @pytest.mark.asyncio
    async def test_batch_property_distance_performance(
        self, route_service, mock_location_service
    ):
        """Test performance of batch property distance calculations."""
        reference_point = (18.4861, -69.9312)  # Santo Domingo

        # Generate 50 property locations around Santo Domingo
        property_locations = []
        for i in range(50):
            lat = 18.4861 + (i * 0.01) - 0.25  # Spread around Santo Domingo
            lng = -69.9312 + (i * 0.01) - 0.25
            property_locations.append((f"prop_{i}", lat, lng))

        start_time = asyncio.get_event_loop().time()

        results = await route_service.calculate_property_distances(
            reference_point, property_locations, "Car"
        )

        end_time = asyncio.get_event_loop().time()
        execution_time = end_time - start_time

        # Should complete within reasonable time (allowing for batching delays)
        assert execution_time < 30.0  # 30 seconds max for 50 properties
        assert len(results) == 50

        # Results should be sorted by distance
        distances = [result.distance_km for result in results]
        assert distances == sorted(distances)

    @pytest.mark.asyncio
    async def test_travel_time_matrix_performance(
        self, route_service, mock_location_service
    ):
        """Test performance of travel time matrix calculations."""
        # 5 origins and 5 destinations (25 route calculations)
        origins = [
            (18.4861, -69.9312),  # Santo Domingo
            (19.4515, -70.6969),  # Santiago
            (19.7930, -70.6869),  # Puerto Plata
            (18.4264, -68.7317),  # La Romana
            (18.5601, -68.3725),  # Punta Cana
        ]

        destinations = origins.copy()  # Same locations as destinations

        start_time = asyncio.get_event_loop().time()

        matrix = await route_service.get_travel_time_matrix(
            origins, destinations, "Car"
        )

        end_time = asyncio.get_event_loop().time()
        execution_time = end_time - start_time

        # Should complete within reasonable time
        assert execution_time < 15.0  # 15 seconds max for 25 calculations
        assert len(matrix) == 5
        assert all(len(row) == 5 for row in matrix)

        # Diagonal should be minimal (same origin and destination)
        for i in range(5):
            assert matrix[i][i] < 5.0  # Less than 5 minutes for same location
