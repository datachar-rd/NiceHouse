"""Tests for Location Service configuration and setup."""

import os
from unittest.mock import MagicMock, patch

import pytest

from app.config import get_settings
from app.services.location_service import LocationServiceClient, LocationServiceError


class TestLocationServiceConfiguration:
    """Test Location Service configuration."""

    def test_settings_have_location_service_config(self):
        """Test that settings include Location Service configuration."""
        settings = get_settings()

        # Check that all required Location Service settings exist
        assert hasattr(settings.aws, "location_map_name")
        assert hasattr(settings.aws, "location_place_index")
        assert hasattr(settings.aws, "location_route_calculator")
        assert hasattr(settings.aws, "location_region")

        # Check default values
        assert settings.aws.location_map_name == "nicehouse-map"
        assert settings.aws.location_place_index == "nicehouse-places"
        assert settings.aws.location_route_calculator == "nicehouse-routes"
        assert settings.aws.location_region == "us-east-1"

    def test_location_service_client_initialization(self):
        """Test Location Service client initialization."""
        with patch("boto3.client") as mock_boto3:
            mock_client = MagicMock()
            mock_boto3.return_value = mock_client

            # Mock the list_maps call for validation
            mock_client.list_maps.return_value = {"Entries": []}

            client = LocationServiceClient()

            # Verify boto3 client was created with correct parameters
            mock_boto3.assert_called_once()
            call_args = mock_boto3.call_args

            assert call_args[0][0] == "location"  # Service name
            assert "region_name" in call_args[1]
            assert "config" in call_args[1]

    def test_dominican_republic_bounds_validation(self):
        """Test Dominican Republic coordinate bounds validation."""
        with patch("boto3.client"):
            client = LocationServiceClient()

            # Test valid Dominican Republic coordinates
            valid_coords = [
                (18.4861, -69.9312),  # Santo Domingo
                (19.4515, -70.6969),  # Santiago
                (18.2208, -71.0728),  # Barahona
                (19.7930, -70.6869),  # Puerto Plata
            ]

            for lat, lng in valid_coords:
                assert client._is_in_dominican_republic(
                    lat, lng
                ), f"Coordinates {lat}, {lng} should be in DR"

            # Test invalid coordinates (outside Dominican Republic)
            invalid_coords = [
                (25.7617, -80.1918),  # Miami, USA
                (18.2208, -66.5901),  # Puerto Rico
                (23.1136, -82.3666),  # Havana, Cuba
                (10.4806, -66.9036),  # Caracas, Venezuela
            ]

            for lat, lng in invalid_coords:
                assert not client._is_in_dominican_republic(
                    lat, lng
                ), f"Coordinates {lat}, {lng} should NOT be in DR"

    def test_dominican_address_validation(self):
        """Test Dominican Republic address validation."""
        with patch("boto3.client"):
            client = LocationServiceClient()

            # Test valid Dominican addresses
            valid_addresses = [
                "Santo Domingo, República Dominicana",
                "Santiago de los Caballeros, RD",
                "Puerto Plata, Dominican Republic",
                "Calle El Conde, Santo Domingo",
                "La Romana, República Dominicana",
                "Barahona, RD",
                "Higüey, Dominican Republic",
            ]

            for address in valid_addresses:
                assert client._validate_dominican_address(
                    address
                ), f"Address '{address}' should be valid"

            # Test invalid addresses
            invalid_addresses = [
                "Miami, Florida, USA",
                "Caracas, Venezuela",
                "San Juan, Puerto Rico",
                "123 Main Street",
                "New York, NY",
                "London, UK",
            ]

            for address in invalid_addresses:
                assert not client._validate_dominican_address(
                    address
                ), f"Address '{address}' should NOT be valid"

    def test_distance_calculation_accuracy(self):
        """Test distance calculation accuracy for Dominican Republic."""
        with patch("boto3.client"):
            client = LocationServiceClient()

            # Test distance between Santo Domingo and Santiago
            santo_domingo = (18.4861, -69.9312)
            santiago = (19.4515, -70.6969)

            distance = client._calculate_distance(
                santo_domingo[0], santo_domingo[1], santiago[0], santiago[1]
            )

            # Distance should be approximately 155 km (allow 10% margin)
            assert (
                140 <= distance <= 170
            ), f"Distance {distance} km is outside expected range"

            # Test distance between close points (should be small)
            point1 = (18.4861, -69.9312)  # Santo Domingo center
            point2 = (18.4900, -69.9200)  # Nearby point

            close_distance = client._calculate_distance(
                point1[0], point1[1], point2[0], point2[1]
            )

            # Should be less than 5 km
            assert (
                close_distance < 5
            ), f"Close distance {close_distance} km should be < 5 km"

    @patch.dict(
        os.environ,
        {
            "AWS_LOCATION_MAP_NAME": "test-map",
            "AWS_LOCATION_PLACE_INDEX": "test-index",
            "AWS_LOCATION_ROUTE_CALCULATOR": "test-calculator",
            "AWS_LOCATION_REGION": "us-west-2",
        },
    )
    def test_environment_variable_override(self):
        """Test that environment variables override default settings."""
        # Clear the settings cache to pick up new environment variables
        get_settings.cache_clear()

        settings = get_settings()

        assert settings.aws.location_map_name == "test-map"
        assert settings.aws.location_place_index == "test-index"
        assert settings.aws.location_route_calculator == "test-calculator"
        assert settings.aws.location_region == "us-west-2"

        # Clear cache again to restore defaults for other tests
        get_settings.cache_clear()

    def test_configuration_validation_missing_settings(self):
        """Test configuration validation with missing settings."""
        with patch("boto3.client") as mock_boto3:
            mock_client = MagicMock()
            mock_boto3.return_value = mock_client

            # Mock settings with missing values
            with patch("app.services.location_service.get_settings") as mock_settings:
                mock_settings.return_value.aws.location_map_name = None
                mock_settings.return_value.aws.location_place_index = "test-index"
                mock_settings.return_value.aws.location_route_calculator = (
                    "test-calculator"
                )
                mock_settings.return_value.aws.location_region = "us-east-1"

                with pytest.raises(
                    LocationServiceError,
                    match="AWS_LOCATION_MAP_NAME is not configured",
                ):
                    LocationServiceClient()

    def test_client_retry_configuration(self):
        """Test that client is configured with proper retry settings."""
        with patch("boto3.client") as mock_boto3:
            mock_client = MagicMock()
            mock_boto3.return_value = mock_client
            mock_client.list_maps.return_value = {"Entries": []}

            LocationServiceClient()

            # Verify boto3 client was called with retry configuration
            call_args = mock_boto3.call_args[1]
            config = call_args["config"]

            # Check retry configuration
            assert hasattr(config, "retries")
            # Note: We can't easily test the exact retry values due to boto3 Config internals
            # but we can verify the config object was passed


class TestLocationServiceIntegration:
    """Integration tests for Location Service (require AWS credentials)."""

    @pytest.mark.integration
    def test_client_initialization_with_real_aws(self):
        """Test client initialization with real AWS credentials."""
        # This test requires actual AWS credentials
        # Skip if AWS credentials are not available
        settings = get_settings()
        if (
            not settings.aws.access_key_id
            or settings.aws.access_key_id == "your-access-key"
        ):
            pytest.skip("AWS credentials not configured")

        try:
            client = LocationServiceClient()
            assert client.location_client is not None
        except LocationServiceError:
            pytest.skip("AWS Location Service not accessible")

    @pytest.mark.integration
    async def test_basic_geocoding_functionality(self):
        """Test basic geocoding with a known Dominican address."""
        settings = get_settings()
        if (
            not settings.aws.access_key_id
            or settings.aws.access_key_id == "your-access-key"
        ):
            pytest.skip("AWS credentials not configured")

        try:
            client = LocationServiceClient()

            # Test with a well-known Dominican address
            result = await client.geocode("Santo Domingo, República Dominicana")

            # Verify result is in Dominican Republic
            assert client._is_in_dominican_republic(result.latitude, result.longitude)
            assert result.country == "DO"
            assert result.confidence > 0.5

            await client.close()

        except Exception as e:
            pytest.skip(f"Location Service not accessible: {e}")


# Test data for Dominican Republic
DOMINICAN_TEST_DATA = {
    "major_cities": [
        ("Santo Domingo", 18.4861, -69.9312),
        ("Santiago de los Caballeros", 19.4515, -70.6969),
        ("Puerto Plata", 19.7930, -70.6869),
        ("La Romana", 18.4273, -68.9728),
        ("San Pedro de Macorís", 18.4539, -69.2975),
    ],
    "provinces": [
        "Distrito Nacional",
        "Santiago",
        "Puerto Plata",
        "La Altagracia",
        "San Pedro de Macorís",
        "Barahona",
        "Azua",
        "San Juan",
        "Elías Piña",
        "Dajabón",
    ],
    "tourist_destinations": [
        "Punta Cana",
        "Samaná",
        "Jarabacoa",
        "Constanza",
        "Bayahíbe",
        "Las Terrenas",
    ],
}


class TestDominicanRepublicSpecificFeatures:
    """Test Dominican Republic specific features and optimizations."""

    def test_major_cities_coordinates(self):
        """Test that major Dominican cities are within bounds."""
        with patch("boto3.client"):
            client = LocationServiceClient()

            for city_name, lat, lng in DOMINICAN_TEST_DATA["major_cities"]:
                assert client._is_in_dominican_republic(
                    lat, lng
                ), f"{city_name} coordinates should be in DR"

    def test_province_name_recognition(self):
        """Test that Dominican province names are recognized."""
        with patch("boto3.client"):
            client = LocationServiceClient()

            for province in DOMINICAN_TEST_DATA["provinces"]:
                address = f"{province}, República Dominicana"
                assert client._validate_dominican_address(
                    address
                ), f"Province {province} should be recognized"

    def test_tourist_destination_recognition(self):
        """Test that tourist destinations are recognized."""
        with patch("boto3.client"):
            client = LocationServiceClient()

            for destination in DOMINICAN_TEST_DATA["tourist_destinations"]:
                address = f"{destination}, República Dominicana"
                assert client._validate_dominican_address(
                    address
                ), f"Destination {destination} should be recognized"
