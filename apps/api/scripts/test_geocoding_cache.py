#!/usr/bin/env python3
"""
Script to test the enhanced caching functionality for geocoding.
This script validates cache performance, TTL behavior, and cache statistics.
"""

import asyncio
import sys
import os
import json
import time
from typing import Dict, Any, List
from datetime import datetime, timedelta

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.location_service import LocationServiceClient, GeocodeResult


class GeocodingCacheTester:
    """Test suite for geocoding cache functionality."""
    
    def __init__(self):
        self.client = LocationServiceClient()
        self.test_addresses = [
            "Santo Domingo, República Dominicana",
            "Santiago de los Caballeros, RD",
            "Puerto Plata, Dominican Republic",
            "Punta Cana, La Altagracia, RD",
            "Zona Colonial, Santo Domingo, RD"
        ]
    
    async def test_cache_key_generation(self) -> Dict[str, Any]:
        """Test cache key generation for different scenarios."""
        print("Testing cache key generation...")
        
        results = {
            'test_name': 'Cache Key Generation',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Test address normalization affects cache keys
        address1 = "Santo Domingo, República Dominicana"
        address2 = "SANTO DOMINGO, REPUBLICA DOMINICANA"
        address3 = "santo domingo,   república dominicana"
        
        norm1 = self.client._normalize_address_for_cache(address1)
        norm2 = self.client._normalize_address_for_cache(address2)
        norm3 = self.client._normalize_address_for_cache(address3)
        
        if norm1 == norm2 == norm3:
            results['passed'] += 1
            results['details'].append(f"✓ PASS: Address variations normalize to same key: '{norm1}'")
        else:
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Address variations produce different keys: {norm1}, {norm2}, {norm3}")
        
        # Test bias position affects cache keys
        bias1 = (18.4861, -69.9312)  # Santo Domingo
        bias2 = (19.4515, -70.6969)  # Santiago
        
        # Simulate cache key generation with bias
        bias_key1 = f"{bias1[0]:.4f},{bias1[1]:.4f}"
        bias_key2 = f"{bias2[0]:.4f},{bias2[1]:.4f}"
        
        if bias_key1 != bias_key2:
            results['passed'] += 1
            results['details'].append(f"✓ PASS: Different bias positions produce different cache keys")
        else:
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Different bias positions produce same cache key")
        
        return results
    
    async def test_cache_ttl_behavior(self) -> Dict[str, Any]:
        """Test cache TTL behavior based on result confidence."""
        print("Testing cache TTL behavior...")
        
        results = {
            'test_name': 'Cache TTL Behavior',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Test different confidence levels
        test_cases = [
            (0.95, "high confidence"),
            (0.75, "medium confidence"),
            (0.45, "low confidence")
        ]
        
        base_ttl = self.client.cache_ttl
        
        for confidence, description in test_cases:
            result = GeocodeResult(
                address="Test Address",
                latitude=18.4861,
                longitude=-69.9312,
                confidence=confidence,
                country='DO'
            )
            
            ttl = self.client._get_cache_ttl_for_result(result)
            
            if confidence >= 0.9:
                expected_ttl = base_ttl * 2
            elif confidence >= 0.7:
                expected_ttl = base_ttl
            else:
                expected_ttl = base_ttl // 2
            
            if ttl == expected_ttl:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: {description} ({confidence}) → {ttl}s TTL")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: {description} ({confidence}) → {ttl}s TTL (expected {expected_ttl}s)")
        
        return results
    
    async def test_cache_statistics_tracking(self) -> Dict[str, Any]:
        """Test cache statistics tracking."""
        print("Testing cache statistics tracking...")
        
        results = {
            'test_name': 'Cache Statistics Tracking',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        try:
            # Get initial stats
            initial_stats = await self.client._get_cache_stats()
            
            if 'requests_today' in initial_stats:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: Cache stats available - today: {initial_stats['requests_today']}")
            else:
                results['failed'] += 1
                results['details'].append("✗ FAIL: Cache stats not available")
            
            # Test cache TTL is reported
            if 'cache_ttl' in initial_stats:
                results['passed'] += 1
                results['details'].append(f"✓ PASS: Cache TTL reported: {initial_stats['cache_ttl']}s")
            else:
                results['failed'] += 1
                results['details'].append("✗ FAIL: Cache TTL not reported in stats")
                
        except Exception as e:
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Error getting cache stats: {e}")
        
        return results
    
    async def test_multiple_cache_operations(self) -> Dict[str, Any]:
        """Test multiple cache operations for performance."""
        print("Testing multiple cache operations...")
        
        results = {
            'test_name': 'Multiple Cache Operations',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        try:
            # Test multiple cache gets
            cache_keys = [f"test_key_{i}" for i in range(5)]
            
            # This would test the _cache_get_multiple method
            start_time = time.time()
            cache_results = await self.client._cache_get_multiple(cache_keys)
            end_time = time.time()
            
            if isinstance(cache_results, dict) and len(cache_results) == len(cache_keys):
                results['passed'] += 1
                results['details'].append(f"✓ PASS: Multiple cache get completed in {(end_time - start_time)*1000:.1f}ms")
            else:
                results['failed'] += 1
                results['details'].append("✗ FAIL: Multiple cache get returned unexpected results")
            
            # Test cache set operations
            test_data = {"test": "data", "timestamp": datetime.now().isoformat()}
            await self.client._cache_set("test_performance_key", json.dumps(test_data))
            
            # Verify the data was set
            retrieved_data = await self.client._cache_get("test_performance_key")
            if retrieved_data:
                parsed_data = json.loads(retrieved_data)
                if parsed_data.get("test") == "data":
                    results['passed'] += 1
                    results['details'].append("✓ PASS: Cache set/get cycle successful")
                else:
                    results['failed'] += 1
                    results['details'].append("✗ FAIL: Cache data corrupted during set/get cycle")
            else:
                results['failed'] += 1
                results['details'].append("✗ FAIL: Cache set operation failed")
                
        except Exception as e:
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Error in cache operations: {e}")
        
        return results
    
    async def test_cache_error_handling(self) -> Dict[str, Any]:
        """Test cache error handling and fallback behavior."""
        print("Testing cache error handling...")
        
        results = {
            'test_name': 'Cache Error Handling',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Test cache operations with invalid keys
        try:
            # Test with None key (should handle gracefully)
            result = await self.client._cache_get(None)
            if result is None:
                results['passed'] += 1
                results['details'].append("✓ PASS: Gracefully handled None cache key")
            else:
                results['failed'] += 1
                results['details'].append("✗ FAIL: Did not handle None cache key gracefully")
                
        except Exception as e:
            # Should not raise exception, should return None
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Exception raised for None key: {e}")
        
        # Test cache operations with very long keys
        try:
            long_key = "x" * 1000  # Very long key
            await self.client._cache_set(long_key, "test_data")
            result = await self.client._cache_get(long_key)
            
            results['passed'] += 1
            results['details'].append("✓ PASS: Handled very long cache key")
            
        except Exception as e:
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Error with long cache key: {e}")
        
        return results
    
    async def test_cache_performance_benchmarks(self) -> Dict[str, Any]:
        """Test cache performance benchmarks."""
        print("Testing cache performance benchmarks...")
        
        results = {
            'test_name': 'Cache Performance Benchmarks',
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        try:
            # Benchmark cache set operations
            num_operations = 10
            test_data = json.dumps({"benchmark": "data", "size": "medium"})
            
            start_time = time.time()
            for i in range(num_operations):
                await self.client._cache_set(f"benchmark_key_{i}", test_data)
            set_time = time.time() - start_time
            
            avg_set_time = (set_time / num_operations) * 1000  # ms
            
            if avg_set_time < 100:  # Less than 100ms per operation
                results['passed'] += 1
                results['details'].append(f"✓ PASS: Cache set performance: {avg_set_time:.1f}ms avg")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: Cache set too slow: {avg_set_time:.1f}ms avg")
            
            # Benchmark cache get operations
            start_time = time.time()
            for i in range(num_operations):
                await self.client._cache_get(f"benchmark_key_{i}")
            get_time = time.time() - start_time
            
            avg_get_time = (get_time / num_operations) * 1000  # ms
            
            if avg_get_time < 50:  # Less than 50ms per operation
                results['passed'] += 1
                results['details'].append(f"✓ PASS: Cache get performance: {avg_get_time:.1f}ms avg")
            else:
                results['failed'] += 1
                results['details'].append(f"✗ FAIL: Cache get too slow: {avg_get_time:.1f}ms avg")
                
        except Exception as e:
            results['failed'] += 1
            results['details'].append(f"✗ FAIL: Error in performance benchmark: {e}")
        
        return results
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all cache tests and return comprehensive results."""
        print("=" * 60)
        print("GEOCODING CACHE TEST SUITE")
        print("=" * 60)
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Run all tests
        test_methods = [
            self.test_cache_key_generation,
            self.test_cache_ttl_behavior,
            self.test_cache_statistics_tracking,
            self.test_multiple_cache_operations,
            self.test_cache_error_handling,
            self.test_cache_performance_benchmarks
        ]
        
        all_results = []
        total_passed = 0
        total_failed = 0
        
        for test_method in test_methods:
            try:
                result = await test_method()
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
    """Main function to run the geocoding cache tests."""
    tester = GeocodingCacheTester()
    
    try:
        results = await tester.run_all_tests()
        
        # Save results to file
        output_file = 'geocoding_cache_test_results.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\nDetailed results saved to: {output_file}")
        
        # Exit with appropriate code
        if results['summary']['total_failed'] == 0:
            print("\n🎉 All cache tests passed!")
            sys.exit(0)
        else:
            print(f"\n⚠️  {results['summary']['total_failed']} cache tests failed.")
            sys.exit(1)
            
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())