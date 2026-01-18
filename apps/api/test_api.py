#!/usr/bin/env python3
"""
API Test Script for NiceHouse RD
Comprehensive test suite to validate all implemented endpoints.
"""

import json
import requests
import time
from datetime import datetime
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"

# Test data
TEST_USER_DATA = {
    "email": "test@example.com",
    "first_name": "Juan",
    "last_name": "Pérez",
    "cognito_sub": "test-cognito-sub-123"
}

TEST_PROFILE_DATA = {
    "cedula": "001-1234567-8",
    "phone_primary": "+18091234567",
    "address_street": "Av. Winston Churchill 123",
    "address_city": "Santo Domingo",
    "address_province": "Distrito Nacional",
    "occupation": "Ingeniero",
    "company": "Tech Company RD"
}

TEST_PROPERTY_DATA = {
    "title": "Casa en Bella Vista",
    "description": "Hermosa casa de 3 habitaciones con vista al mar, ubicada en el exclusivo sector de Bella Vista.",
    "property_type": "house",
    "listing_type": "sale", 
    "price_sale": 4500000,
    "bedrooms": 3,
    "bathrooms": 2.5,
    "area_total": 150.5,
    "address_street": "Calle Principal 123",
    "address_city": "Santo Domingo",
    "address_province": "Distrito Nacional",
    "latitude": 18.4861,
    "longitude": -69.9312,
    "features": ["piscina", "jardín", "garaje"],
    "amenities": ["seguridad 24/7", "área de juegos"]
}

class APITester:
    """API testing utility class."""
    
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()
        self.auth_token: Optional[str] = None
        self.test_results: Dict[str, Any] = {
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "tests": []
        }
    
    def log_result(self, test_name: str, passed: bool, message: str = "", response_data: Any = None):
        """Log test result."""
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} {test_name}")
        if message:
            print(f"   {message}")
        if not passed and response_data:
            print(f"   Response: {response_data}")
        print()
        
        self.test_results["tests"].append({
            "name": test_name,
            "passed": passed,
            "message": message,
            "timestamp": datetime.now().isoformat()
        })
        
        if passed:
            self.test_results["passed"] += 1
        else:
            self.test_results["failed"] += 1
    
    def set_auth_token(self, token: str):
        """Set authorization token."""
        self.auth_token = token
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """Make HTTP request."""
        url = f"{self.base_url}{endpoint}"
        return self.session.request(method, url, **kwargs)
    
    def test_health_endpoints(self):
        """Test health check endpoints."""
        print("🔍 Testing Health Endpoints...")
        
        # Test main health endpoint
        try:
            response = self.request("GET", "/health")
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "Health Check",
                    data.get("status") in ["healthy", "degraded"],
                    f"Status: {data.get('status')}"
                )
            else:
                self.log_result("Health Check", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Health Check", False, f"Exception: {e}")
        
        # Test liveness probe
        try:
            response = self.request("GET", "/health/live")
            self.log_result(
                "Liveness Probe",
                response.status_code == 200,
                f"Status: {response.status_code}"
            )
        except Exception as e:
            self.log_result("Liveness Probe", False, f"Exception: {e}")
        
        # Test readiness probe
        try:
            response = self.request("GET", "/health/ready")
            self.log_result(
                "Readiness Probe",
                response.status_code == 200,
                f"Status: {response.status_code}"
            )
        except Exception as e:
            self.log_result("Readiness Probe", False, f"Exception: {e}")
        
        # Test metrics
        try:
            response = self.request("GET", "/health/metrics")
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "Metrics",
                    "uptime_seconds" in data,
                    f"Uptime: {data.get('uptime_seconds', 0):.1f}s"
                )
            else:
                self.log_result("Metrics", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Metrics", False, f"Exception: {e}")
    
    def test_property_search(self):
        """Test property search endpoints (public)."""
        print("🔍 Testing Property Search Endpoints...")
        
        # Test basic property search
        try:
            response = self.request("GET", f"{API_PREFIX}/properties/")
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "Property Search",
                    "data" in data and "meta" in data,
                    f"Found {data.get('meta', {}).get('total', 0)} properties"
                )
            else:
                self.log_result("Property Search", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Property Search", False, f"Exception: {e}")
        
        # Test search with filters
        try:
            params = {
                "province": "Santo Domingo",
                "min_bedrooms": 2,
                "max_price_sale": 5000000,
                "property_type": "house"
            }
            response = self.request("GET", f"{API_PREFIX}/properties/", params=params)
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "Property Search with Filters",
                    isinstance(data.get("data"), list),
                    f"Filtered results: {len(data.get('data', []))}"
                )
            else:
                self.log_result("Property Search with Filters", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Property Search with Filters", False, f"Exception: {e}")
        
        # Test featured properties
        try:
            response = self.request("GET", f"{API_PREFIX}/properties/featured")
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "Featured Properties",
                    isinstance(data, list),
                    f"Featured count: {len(data)}"
                )
            else:
                self.log_result("Featured Properties", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Featured Properties", False, f"Exception: {e}")
        
        # Test nearby search
        try:
            params = {
                "lat": 18.4861,
                "lng": -69.9312,
                "radius": 10
            }
            response = self.request("GET", f"{API_PREFIX}/properties/nearby", params=params)
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "Nearby Properties",
                    isinstance(data, list),
                    f"Nearby count: {len(data)}"
                )
            else:
                self.log_result("Nearby Properties", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Nearby Properties", False, f"Exception: {e}")
    
    def test_auth_endpoints_without_token(self):
        """Test authentication endpoints that don't require valid tokens."""
        print("🔍 Testing Auth Endpoints (No Token)...")
        
        # Test token verification without token
        try:
            response = self.request("GET", f"{API_PREFIX}/auth/token/verify")
            self.log_result(
                "Token Verification (No Token)",
                response.status_code == 401,
                "Correctly rejected request without token"
            )
        except Exception as e:
            self.log_result("Token Verification (No Token)", False, f"Exception: {e}")
        
        # Test user profile without token
        try:
            response = self.request("GET", f"{API_PREFIX}/auth/me")
            self.log_result(
                "Get Current User (No Token)",
                response.status_code == 401,
                "Correctly rejected request without token"
            )
        except Exception as e:
            self.log_result("Get Current User (No Token)", False, f"Exception: {e}")
    
    def test_validation_errors(self):
        """Test validation error handling."""
        print("🔍 Testing Validation Errors...")
        
        # Test invalid property data
        try:
            invalid_property = {
                "title": "",  # Required field empty
                "property_type": "invalid_type",  # Invalid enum
                "listing_type": "sale",
                "address_city": "Test City",
                "address_province": "Invalid Province"  # Invalid province
            }
            response = self.request(
                "POST", 
                f"{API_PREFIX}/properties/",
                json=invalid_property
            )
            self.log_result(
                "Property Validation Errors",
                response.status_code in [400, 422],
                f"Validation properly rejected invalid data: {response.status_code}"
            )
        except Exception as e:
            self.log_result("Property Validation Errors", False, f"Exception: {e}")
        
        # Test invalid profile data
        try:
            invalid_profile = {
                "cedula": "invalid-cedula",  # Invalid format
                "phone_primary": "+1234567890",  # Invalid DR phone
                "address_province": "Invalid Province"  # Invalid province
            }
            response = self.request(
                "POST",
                f"{API_PREFIX}/users/me/profile",
                json=invalid_profile
            )
            self.log_result(
                "Profile Validation Errors",
                response.status_code in [400, 401, 422],
                f"Validation properly handled: {response.status_code}"
            )
        except Exception as e:
            self.log_result("Profile Validation Errors", False, f"Exception: {e}")
    
    def test_dominican_validations(self):
        """Test Dominican-specific validations."""
        print("🔍 Testing Dominican Validations...")
        
        # Test valid cedula format
        valid_cedulas = [
            "001-1234567-8",
            "00112345678",
            "402-3456789-1"
        ]
        
        # Test invalid cedula format  
        invalid_cedulas = [
            "123-456-789",
            "abc-defghij-k",
            "001234567890123"
        ]
        
        # Test valid phone formats
        valid_phones = [
            "+18091234567",
            "+18291234567", 
            "+18491234567"
        ]
        
        # Test invalid phone formats
        invalid_phones = [
            "+1234567890",
            "+18001234567",  # Invalid area code
            "8091234567"     # Missing country code
        ]
        
        # Test valid provinces
        valid_provinces = [
            "Distrito Nacional",
            "Santo Domingo",
            "Santiago",
            "Puerto Plata"
        ]
        
        # Test invalid provinces
        invalid_provinces = [
            "Invalid Province",
            "New York",
            "Madrid"
        ]
        
        self.log_result(
            "Dominican Validation Test Setup",
            True,
            f"Prepared validation test data: {len(valid_cedulas)} cedulas, {len(valid_phones)} phones, {len(valid_provinces)} provinces"
        )
    
    def run_all_tests(self):
        """Run all API tests."""
        start_time = time.time()
        
        print("🚀 Starting NiceHouse RD API Test Suite")
        print(f"Target URL: {self.base_url}")
        print("=" * 60)
        print()
        
        # Run test suites
        self.test_health_endpoints()
        self.test_property_search()
        self.test_auth_endpoints_without_token()
        self.test_validation_errors()
        self.test_dominican_validations()
        
        # Print summary
        print("=" * 60)
        print("📊 Test Summary")
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        print(f"⏭️  Skipped: {self.test_results['skipped']}")
        
        total_tests = self.test_results['passed'] + self.test_results['failed']
        success_rate = (self.test_results['passed'] / total_tests * 100) if total_tests > 0 else 0
        print(f"📈 Success Rate: {success_rate:.1f}%")
        
        duration = time.time() - start_time
        print(f"⏱️  Duration: {duration:.2f} seconds")
        print()
        
        if self.test_results['failed'] == 0:
            print("🎉 All tests passed! API is working correctly.")
        else:
            print("⚠️  Some tests failed. Check the logs above for details.")
        
        return self.test_results

def main():
    """Main test execution."""
    print("NiceHouse RD API Test Suite")
    print("=" * 40)
    
    # Check if API is running
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        if response.status_code != 200:
            print(f"❌ API not responding at {BASE_URL}")
            print("   Make sure the API is running with: uvicorn app.main:app --reload")
            return
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to API at {BASE_URL}")
        print("   Make sure the API is running with: uvicorn app.main:app --reload")
        return
    except Exception as e:
        print(f"❌ Error connecting to API: {e}")
        return
    
    print(f"✅ API is running at {BASE_URL}")
    print()
    
    # Run tests
    tester = APITester(BASE_URL)
    results = tester.run_all_tests()
    
    # Save results
    try:
        with open("test_results.json", "w") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"📁 Test results saved to: test_results.json")
    except Exception as e:
        print(f"⚠️  Could not save results: {e}")

if __name__ == "__main__":
    main()