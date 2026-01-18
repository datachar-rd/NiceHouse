"""Tests for Dominican Republic specific geocoding functionality."""

import json
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.location_service import (
    GeocodeResult,
    GeocodingError,
    LocationServiceClient,
)


class TestDominicanGeocodingValidation:
    """Test Dominican Republic address validation and geocoding accuracy."""

    @pytest.fixture
    def location_client(self):
        """Create a LocationServiceClient instance for testing."""
        return LocationServiceClient()

    @pytest.fixture
    def mock_boto3_client(self):
        """Mock boto3 Location Service client."""
        with patch("boto3.client") as mock_client:
            mock_instance = MagicMock()
            mock_client.return_value = mock_instance
            yield mock_instance

    # Redis removed; no cache client to mock

    # Dominican Republic test data
    VALID_DOMINICAN_ADDRESSES = [
        # Major cities
        "Santo Domingo, República Dominicana",
        "Santiago de los Caballeros, RD",
        "Puerto Plata, Dominican Republic",
        "La Romana, República Dominicana",
        "San Pedro de Macorís, RD",
        "Barahona, República Dominicana",
        "Higüey, La Altagracia, RD",
        "Moca, Espaillat, República Dominicana",
        "Bonao, Monseñor Nouel, RD",
        "Azua, República Dominicana",
        # Specific neighborhoods and sectors
        "Zona Colonial, Santo Domingo, RD",
        "Piantini, Santo Domingo, República Dominicana",
        "Naco, Santo Domingo, RD",
        "Bella Vista, Santo Domingo, República Dominicana",
        "Gazcue, Santo Domingo, RD",
        "Los Cacicazgos, Santo Domingo, República Dominicana",
        "Serrallés, Santo Domingo, RD",
        "Mirador Sur, Santo Domingo, República Dominicana",
        "Villa Mella, Santo Domingo Norte, RD",
        "Los Alcarrizos, Santo Domingo Oeste, República Dominicana",
        # Street addresses
        "Calle El Conde, Zona Colonial, Santo Domingo, RD",
        "Avenida 27 de Febrero, Santo Domingo, República Dominicana",
        "Malecón de Santo Domingo, Distrito Nacional, RD",
        "Avenida Winston Churchill, Piantini, Santo Domingo, RD",
        "Calle José Reyes, Santiago, República Dominicana",
        "Autopista Duarte, Santiago, RD",
        "Carretera Mella, San Pedro de Macorís, República Dominicana",
        # Tourist areas
        "Punta Cana, La Altagracia, RD",
        "Bávaro, Punta Cana, República Dominicana",
        "Cap Cana, La Altagracia, RD",
        "Sosúa, Puerto Plata, República Dominicana",
        "Cabarete, Puerto Plata, RD",
        "Juan Dolio, San Pedro de Macorís, República Dominicana",
        "Boca Chica, Santo Domingo Este, RD",
        "Samaná, República Dominicana",
        "Las Terrenas, Samaná, RD",
        "Jarabacoa, La Vega, República Dominicana",
        # Urbanizations and residential areas
        "Urbanización Real, Santo Domingo, RD",
        "Residencial Los Jardines, Santiago, República Dominicana",
        "Sector Los Ríos, Santo Domingo Este, RD",
        "Ensanche Ozama, Santo Domingo Este, República Dominicana",
        "Villa Francisca, Santo Domingo, RD",
        "Ciudad Nueva, Santo Domingo, República Dominicana",
        "Ensanche Luperón, Santo Domingo, RD",
        "Los Prados, Santo Domingo, República Dominicana",
    ]

    INVALID_NON_DOMINICAN_ADDRESSES = [
        "Miami, Florida, USA",
        "Caracas, Venezuela",
        "San Juan, Puerto Rico",
        "Havana, Cuba",
        "Kingston, Jamaica",
        "Port-au-Prince, Haiti",
        "New York, NY, USA",
        "Madrid, Spain",
        "123 Main Street",
        "Generic Address",
        "Somewhere, Nowhere",
    ]

    DOMINICAN_COORDINATES = [
        (18.4861, -69.9312),  # Santo Domingo
        (19.4515, -70.6969),  # Santiago
        (19.7930, -70.6869),  # Puerto Plata
        (18.5601, -68.3725),  # Punta Cana
        (19.2044, -69.3365),  # Samaná
        (18.2208, -71.0728),  # Barahona
        (19.8512, -71.6440),  # Monte Cristi
        (18.7357, -70.1627),  # Azua
        (18.8014, -70.5226),  # San Juan
        (19.6769, -70.0870),  # Moca
        (18.4539, -69.6660),  # Santo Domingo Este
        (18.5001, -69.8597),  # Santo Domingo Oeste
        (18.5765, -69.9370),  # Santo Domingo Norte
        (19.4667, -70.7000),  # Santiago Centro
        (18.4264, -68.7317),  # La Romana
        (18.4539, -70.0290),  # San Cristóbal
        (19.2167, -70.5167),  # La Vega
        (19.0833, -70.8167),  # Bonao
        (18.9667, -70.1667),  # Azua Centro
        (19.3000, -69.8833),  # Nagua
    ]

    NON_DOMINICAN_COORDINATES = [
        (25.7617, -80.1918),  # Miami
        (10.4806, -66.9036),  # Caracas
        (18.2208, -66.5901),  # San Juan, PR
        (23.1136, -82.3666),  # Havana
        (17.9712, -76.7936),  # Kingston
        (18.5944, -72.3074),  # Port-au-Prince
        (40.7128, -74.0060),  # New York
        (40.4168, -3.7038),  # Madrid
        (0.0000, 0.0000),  # Null Island
        (90.0000, 0.0000),  # North Pole
    ]

    @pytest.mark.parametrize("address", VALID_DOMINICAN_ADDRESSES[:10])  # Test first 10
    def test_dominican_address_validation_positive(self, location_client, address):
        """Test that valid Dominican addresses are correctly identified."""
        assert location_client._validate_dominican_address(
            address
        ), f"Failed to validate: {address}"

    @pytest.mark.parametrize("address", INVALID_NON_DOMINICAN_ADDRESSES)
    def test_dominican_address_validation_negative(self, location_client, address):
        """Test that non-Dominican addresses are correctly rejected."""
        assert not location_client._validate_dominican_address(
            address
        ), f"Incorrectly validated: {address}"

    @pytest.mark.parametrize("lat,lng", DOMINICAN_COORDINATES[:10])  # Test first 10
    def test_dominican_coordinates_validation_positive(self, location_client, lat, lng):
        """Test that Dominican coordinates are within bounds."""
        assert location_client._is_in_dominican_republic(
            lat, lng
        ), f"Failed to validate coordinates: {lat}, {lng}"

    @pytest.mark.parametrize("lat,lng", NON_DOMINICAN_COORDINATES)
    def test_dominican_coordinates_validation_negative(self, location_client, lat, lng):
        """Test that non-Dominican coordinates are outside bounds."""
        assert not location_client._is_in_dominican_republic(
            lat, lng
        ), f"Incorrectly validated coordinates: {lat}, {lng}"

    def test_address_normalization_for_cache(self, location_client):
        """Test address normalization for consistent caching."""
        test_cases = [
            ("Santo Domingo, República Dominicana", "santo domingo, rd"),
            ("SANTIAGO DE LOS CABALLEROS, RD", "santiago, rd"),
            ("Puerto   Plata,   Dominican Republic", "puerto plata, rd"),
            ("San Pedro de Macorís, República Dominicana", "san pedro de macoris, rd"),
            ("Santo Domingo de Guzmán, RD", "santo domingo, rd"),
        ]

        for original, expected in test_cases:
            normalized = location_client._normalize_address_for_cache(original)
            assert normalized == expected, f"Expected '{expected}', got '{normalized}'"

    @pytest.mark.asyncio
    async def test_geocode_dominican_address_success(
        self, location_client, mock_boto3_client, mock_redis
    ):
        """Test successful geocoding of Dominican address."""
        # Mock AWS response for Santo Domingo
        mock_boto3_client.search_place_index_for_text.return_value = {
            "Results": [
                {
                    "Place": {
                        "Label": "Santo Domingo, Distrito Nacional, República Dominicana",
                        "Geometry": {"Point": [-69.9312, 18.4861]},
                        "Region": "Distrito Nacional",
                        "Municipality": "Santo Domingo",
                        "PostalCode": "10101",
                        "PlaceId": "place_santo_domingo",
                    },
                    "Relevance": 0.95,
                }
            ]
        }

        mock_redis.get.return_value = None

        result = await location_client.geocode("Santo Domingo, República Dominicana")

        assert isinstance(result, GeocodeResult)
        assert result.latitude == 18.4861
        assert result.longitude == -69.9312
        assert result.confidence == 0.95
        assert result.country == "DO"
        assert result.region == "Distrito Nacional"
        assert result.municipality == "Santo Domingo"

        # Verify AWS API was called with Dominican bias
        mock_boto3_client.search_place_index_for_text.assert_called_once()
        call_args = mock_boto3_client.search_place_index_for_text.call_args[1]
        assert call_args["FilterCountries"] == ["DOM"]
        assert call_args["BiasPosition"] == [-69.9312, 18.4861]  # Santo Domingo bias

    @pytest.mark.asyncio
    async def test_geocode_multiple_results_selection(
        self, location_client, mock_boto3_client, mock_redis
    ):
        """Test selection of best result from multiple geocoding results."""
        # Mock AWS response with multiple results
        mock_boto3_client.search_place_index_for_text.return_value = {
            "Results": [
                {
                    "Place": {
                        "Label": "Santiago, Chile",  # Wrong country
                        "Geometry": {"Point": [-70.6693, -33.4489]},
                        "Region": "Región Metropolitana",
                        "Municipality": "Santiago",
                    },
                    "Relevance": 0.90,
                },
                {
                    "Place": {
                        "Label": "Santiago de los Caballeros, Santiago, República Dominicana",
                        "Geometry": {"Point": [-70.6969, 19.4515]},
                        "Region": "Santiago",
                        "Municipality": "Santiago de los Caballeros",
                        "Street": "Calle del Sol",
                    },
                    "Relevance": 0.85,
                },
                {
                    "Place": {
                        "Label": "Santiago, Dominican Republic",
                        "Geometry": {"Point": [-70.6969, 19.4515]},
                        "Region": "Santiago",
                        "Municipality": "Santiago",
                    },
                    "Relevance": 0.80,
                },
            ]
        }

        mock_redis.get.return_value = None

        result = await location_client.geocode("Santiago, República Dominicana")

        # Should select the Dominican result with street info (higher scored)
        assert result.latitude == 19.4515
        assert result.longitude == -70.6969
        assert result.street_name == "Calle del Sol"
        assert result.municipality == "Santiago de los Caballeros"

    @pytest.mark.asyncio
    async def test_reverse_geocode_dominican_coordinates(
        self, location_client, mock_boto3_client, mock_redis
    ):
        """Test reverse geocoding of Dominican coordinates."""
        # Mock AWS response
        mock_boto3_client.search_place_index_for_position.return_value = {
            "Results": [
                {
                    "Place": {
                        "Label": "Calle El Conde, Zona Colonial, Santo Domingo",
                        "Region": "Distrito Nacional",
                        "Municipality": "Santo Domingo",
                        "Street": "Calle El Conde",
                        "AddressNumber": "123",
                    },
                    "Relevance": 0.90,
                }
            ]
        }

        mock_redis.get.return_value = None

        # Santo Domingo coordinates
        result = await location_client.reverse_geocode(18.4861, -69.9312)

        assert isinstance(result, GeocodeResult)
        assert result.latitude == 18.4861
        assert result.longitude == -69.9312
        assert result.confidence == 0.90
        assert "Santo Domingo" in result.address
        assert "República Dominicana" in result.address
        assert result.street_name == "Calle El Conde"
        assert result.street_number == "123"

    @pytest.mark.asyncio
    async def test_reverse_geocode_outside_dominican_bounds(self, location_client):
        """Test reverse geocoding fails for coordinates outside Dominican Republic."""
        # Miami coordinates
        with pytest.raises(GeocodingError, match="outside Dominican Republic bounds"):
            await location_client.reverse_geocode(25.7617, -80.1918)

        # Puerto Rico coordinates
        with pytest.raises(GeocodingError, match="outside Dominican Republic bounds"):
            await location_client.reverse_geocode(18.2208, -66.5901)

    @pytest.mark.asyncio
    async def test_geocode_caching_behavior(
        self, location_client, mock_boto3_client, mock_redis
    ):
        """Test that geocoding results are properly cached."""
        # First call - cache miss
        mock_redis.get.return_value = None
        mock_boto3_client.search_place_index_for_text.return_value = {
            "Results": [
                {
                    "Place": {
                        "Label": "Santo Domingo, República Dominicana",
                        "Geometry": {"Point": [-69.9312, 18.4861]},
                        "Region": "Distrito Nacional",
                    },
                    "Relevance": 0.95,
                }
            ]
        }

        result1 = await location_client.geocode("Santo Domingo, República Dominicana")

        # Verify cache was set
        mock_redis.setex.assert_called()
        cache_call = mock_redis.setex.call_args
        assert "geocode:v2:" in cache_call[0][0]  # Cache key

        # Second call - cache hit
        cached_data = result1.model_dump_json()
        mock_redis.get.return_value = cached_data
        mock_redis.reset_mock()
        mock_boto3_client.reset_mock()

        result2 = await location_client.geocode("Santo Domingo, República Dominicana")

        # Should not call AWS API again
        mock_boto3_client.search_place_index_for_text.assert_not_called()

        # Results should be identical
        assert result1.model_dump() == result2.model_dump()

    @pytest.mark.asyncio
    async def test_cache_ttl_based_on_confidence(self, location_client, mock_redis):
        """Test that cache TTL varies based on result confidence."""
        # High confidence result
        high_confidence_result = GeocodeResult(
            address="Santo Domingo, República Dominicana",
            latitude=18.4861,
            longitude=-69.9312,
            confidence=0.95,
            country="DO",
        )

        ttl_high = location_client._get_cache_ttl_for_result(high_confidence_result)

        # Low confidence result
        low_confidence_result = GeocodeResult(
            address="Unknown Location, República Dominicana",
            latitude=18.4861,
            longitude=-69.9312,
            confidence=0.3,
            country="DO",
        )

        ttl_low = location_client._get_cache_ttl_for_result(low_confidence_result)

        # High confidence should cache longer
        assert ttl_high > ttl_low
        assert ttl_high == location_client.cache_ttl * 2  # 2 hours
        assert ttl_low == location_client.cache_ttl // 2  # 30 minutes

    def test_dominican_address_formatting(self, location_client):
        """Test Dominican address formatting."""
        test_place = {
            "Street": "Calle El Conde",
            "AddressNumber": "123",
            "Municipality": "Santo Domingo",
            "Region": "Distrito Nacional",
        }

        formatted = location_client._format_dominican_address(test_place)
        expected = (
            "Calle El Conde 123, Santo Domingo, Distrito Nacional, República Dominicana"
        )

        assert formatted == expected

    def test_select_best_dominican_result_scoring(self, location_client):
        """Test scoring algorithm for selecting best Dominican geocoding result."""
        results = [
            {
                "Place": {
                    "Label": "Generic Location",
                    "Geometry": {"Point": [-69.9312, 18.4861]},
                    "Municipality": "Santo Domingo",
                },
                "Relevance": 0.70,
            },
            {
                "Place": {
                    "Label": "Detailed Address",
                    "Geometry": {"Point": [-69.9312, 18.4861]},
                    "Municipality": "Santo Domingo",
                    "Street": "Calle El Conde",
                    "Region": "Distrito Nacional",
                },
                "Relevance": 0.65,
            },
        ]

        best = location_client._select_best_dominican_result(results, "Santo Domingo")

        # Should select the more detailed result despite lower initial relevance
        assert best["Place"]["Street"] == "Calle El Conde"

    @pytest.mark.asyncio
    async def test_geocode_with_bias_position(
        self, location_client, mock_boto3_client, mock_redis
    ):
        """Test geocoding with bias position."""
        mock_redis.get.return_value = None
        mock_boto3_client.search_place_index_for_text.return_value = {
            "Results": [
                {
                    "Place": {
                        "Label": "Santiago, República Dominicana",
                        "Geometry": {"Point": [-70.6969, 19.4515]},
                        "Region": "Santiago",
                    },
                    "Relevance": 0.90,
                }
            ]
        }

        # Geocode with bias towards Santiago
        bias_position = (19.4515, -70.6969)  # Santiago coordinates
        result = await location_client.geocode("Santiago", bias_position=bias_position)

        # Verify bias position was used
        call_args = mock_boto3_client.search_place_index_for_text.call_args[1]
        assert call_args["BiasPosition"] == [-70.6969, 19.4515]  # [lng, lat]

    def test_distance_calculation_accuracy(self, location_client):
        """Test distance calculation accuracy between Dominican cities."""
        # Known distances between major Dominican cities
        test_cases = [
            # (city1_coords, city2_coords, expected_distance_km, tolerance)
            (
                (18.4861, -69.9312),
                (19.4515, -70.6969),
                155,
                10,
            ),  # Santo Domingo to Santiago
            (
                (18.4861, -69.9312),
                (19.7930, -70.6869),
                220,
                15,
            ),  # Santo Domingo to Puerto Plata
            (
                (18.4861, -69.9312),
                (18.5601, -68.3725),
                180,
                15,
            ),  # Santo Domingo to Punta Cana
            (
                (19.4515, -70.6969),
                (19.7930, -70.6869),
                65,
                10,
            ),  # Santiago to Puerto Plata
        ]

        for (lat1, lng1), (lat2, lng2), expected_km, tolerance in test_cases:
            calculated_distance = location_client._calculate_distance(
                lat1, lng1, lat2, lng2
            )

            assert (
                abs(calculated_distance - expected_km) <= tolerance
            ), f"Distance calculation error: expected {expected_km}±{tolerance}km, got {calculated_distance:.1f}km"


@pytest.mark.integration
class TestDominicanGeocodingIntegration:
    """Integration tests for Dominican geocoding with real-world scenarios."""

    def test_common_dominican_address_patterns(self):
        """Test recognition of common Dominican address patterns."""
        client = LocationServiceClient()

        patterns = [
            "Calle 30 de Marzo #45, Gazcue, Santo Domingo",
            "Av. Winston Churchill, Piantini, DN",
            "Sector Los Ríos, Santo Domingo Este",
            "Urbanización Real, Autopista San Isidro",
            "Malecón de Santo Domingo, Distrito Nacional",
            "Carretera Mella Km 15, San Pedro de Macorís",
            "Plaza de la Cultura, Santo Domingo",
            "Zona Colonial, Ciudad Primada",
            "Ensanche Ozama, Santo Domingo Este",
            "Villa Mella, Santo Domingo Norte",
        ]

        for address in patterns:
            assert client._validate_dominican_address(
                address
            ), f"Failed to validate pattern: {address}"

    def test_tourist_area_recognition(self):
        """Test recognition of Dominican tourist areas."""
        client = LocationServiceClient()

        tourist_areas = [
            "Punta Cana Resort, La Altagracia",
            "Bávaro Beach, Punta Cana",
            "Cap Cana Marina, La Altagracia",
            "Sosúa Beach, Puerto Plata",
            "Cabarete Kite Beach, Puerto Plata",
            "Las Terrenas, Samaná Peninsula",
            "Playa Dorada, Puerto Plata",
            "Juan Dolio Beach, San Pedro de Macorís",
            "Boca Chica Beach, Santo Domingo Este",
            "Jarabacoa Mountain Resort, La Vega",
        ]

        for area in tourist_areas:
            assert client._validate_dominican_address(
                area
            ), f"Failed to validate tourist area: {area}"

    def test_business_district_recognition(self):
        """Test recognition of Dominican business districts."""
        client = LocationServiceClient()

        business_areas = [
            "Piantini Business District, Santo Domingo",
            "Naco Financial Center, DN",
            "Bella Vista Commercial Zone",
            "Serrallés Corporate Area",
            "Los Cacicazgos Business Park",
            "Mirador Sur Office Complex",
            "Santiago Centro Comercial",
            "Puerto Plata Free Trade Zone",
            "La Romana Industrial Zone",
            "Haina Port Area, San Cristóbal",
        ]

        for area in business_areas:
            assert client._validate_dominican_address(
                area
            ), f"Failed to validate business area: {area}"
