#!/usr/bin/env python3
"""
Script to run all E2E integration tests for NiceHouse RD
"""

import asyncio
import sys
import os
import subprocess
import json
from datetime import datetime
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

def setup_test_environment():
    """Setup test environment and dependencies"""
    
    print("🔧 Setting up test environment...")
    
    # Set environment variables for testing
    os.environ.update({
        "TESTING": "true",
        "DATABASE_URL": "postgresql+asyncpg://test:test@localhost:5432/nicehouse_test",
        "ELASTICSEARCH_URL": "http://localhost:9200",
        "JWT_SECRET_KEY": "test-secret-key-for-e2e-tests",
        "AWS_ACCESS_KEY_ID": "test-access-key",
        "AWS_SECRET_ACCESS_KEY": "test-secret-key",
        "S3_BUCKET_NAME": "test-bucket",
        "FIREBASE_PROJECT_ID": "test-project",
        "WHATSAPP_API_TOKEN": "test-whatsapp-token"
    })
    
    print("✅ Environment variables set")

def create_sample_documents():
    """Create sample documents for verification tests"""
    
    print("📄 Creating sample documents...")
    
    try:
        # Run the document creation script
        result = subprocess.run([
            sys.executable, 
            "tests/fixtures/create_sample_documents.py"
        ], capture_output=True, text=True, cwd=Path(__file__).parent)
        
        if result.returncode == 0:
            print("✅ Sample documents created")
        else:
            print(f"⚠️  Warning: Could not create sample documents: {result.stderr}")
    
    except Exception as e:
        print(f"⚠️  Warning: Could not create sample documents: {e}")

def run_pytest_tests():
    """Run pytest E2E tests"""
    
    print("🧪 Running pytest E2E tests...")
    
    # Define test files to run
    test_files = [
        "tests/test_e2e_user_journey.py",
        "tests/test_notification_integration.py", 
        "tests/test_verification_integration_e2e.py"
    ]
    
    # Pytest command with coverage and reporting
    pytest_cmd = [
        sys.executable, "-m", "pytest",
        "-v",  # Verbose output
        "--tb=short",  # Short traceback format
        "--durations=10",  # Show 10 slowest tests
        "--cov=app",  # Coverage for app directory
        "--cov-report=html:htmlcov",  # HTML coverage report
        "--cov-report=term-missing",  # Terminal coverage report
        "--junit-xml=test-results.xml",  # JUnit XML for CI
        "-x",  # Stop on first failure
    ] + test_files
    
    try:
        result = subprocess.run(
            pytest_cmd, 
            cwd=Path(__file__).parent,
            timeout=1800  # 30 minutes timeout
        )
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("❌ Tests timed out after 30 minutes")
        return False
    except Exception as e:
        print(f"❌ Error running pytest: {e}")
        return False

def run_custom_e2e_runner():
    """Run custom E2E test runner"""
    
    print("🎯 Running custom E2E test runner...")
    
    try:
        from tests.test_e2e_runner import E2ETestRunner
        
        async def run_tests():
            runner = E2ETestRunner()
            report = await runner.run_all_tests()
            runner.print_report(report)
            
            # Save report
            report_file = f"e2e-report-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            print(f"📄 Detailed report saved to {report_file}")
            
            return report["summary"]["success_rate"] > 80  # 80% success rate threshold
        
        return asyncio.run(run_tests())
        
    except Exception as e:
        print(f"❌ Error running custom E2E runner: {e}")
        return False

def check_prerequisites():
    """Check if all prerequisites are available"""
    
    print("🔍 Checking prerequisites...")
    
    prerequisites = {
        "Python": sys.version_info >= (3, 8),
        "pytest": True,  # Will be checked by import
        "asyncio": True,
        "httpx": True,
        "sqlalchemy": True
    }
    
    # Check Python packages
    required_packages = [
        "pytest", "httpx", "sqlalchemy", "asyncio", "fastapi", 
        "pillow", "elasticsearch"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
            prerequisites[package] = True
        except ImportError:
            prerequisites[package] = False
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing packages: {', '.join(missing_packages)}")
        print("Install with: pip install " + " ".join(missing_packages))
        return False
    
    print("✅ All prerequisites available")
    return True

def generate_summary_report(pytest_success: bool, custom_success: bool):
    """Generate final summary report"""
    
    print("\n" + "="*80)
    print("🎯 E2E INTEGRATION TESTS SUMMARY")
    print("="*80)
    
    print(f"📊 Test Results:")
    print(f"   Pytest Tests: {'✅ PASSED' if pytest_success else '❌ FAILED'}")
    print(f"   Custom E2E Tests: {'✅ PASSED' if custom_success else '❌ FAILED'}")
    
    overall_success = pytest_success and custom_success
    print(f"   Overall Status: {'✅ PASSED' if overall_success else '❌ FAILED'}")
    
    print(f"\n📋 Generated Files:")
    
    # List generated files
    generated_files = []
    for file_path in Path(".").glob("*"):
        if file_path.name.startswith(("test-results", "e2e-report", "htmlcov")):
            generated_files.append(file_path.name)
    
    if generated_files:
        for file_name in generated_files:
            print(f"   📄 {file_name}")
    else:
        print("   No report files generated")
    
    print(f"\n💡 Next Steps:")
    if overall_success:
        print("   • All tests passed! System is ready for deployment")
        print("   • Review coverage report in htmlcov/index.html")
        print("   • Check performance metrics in detailed reports")
    else:
        print("   • Review failed tests and fix issues")
        print("   • Check logs for detailed error information")
        print("   • Verify external service configurations")
    
    print("\n" + "="*80)
    
    return overall_success

def main():
    """Main execution function"""
    
    print("🚀 Starting NiceHouse RD E2E Integration Tests")
    print(f"⏰ Started at: {datetime.now()}")
    
    # Check prerequisites
    if not check_prerequisites():
        print("❌ Prerequisites not met. Exiting.")
        sys.exit(1)
    
    # Setup environment
    setup_test_environment()
    
    # Create sample documents
    create_sample_documents()
    
    # Run pytest tests
    print("\n" + "="*50)
    pytest_success = run_pytest_tests()
    
    # Run custom E2E tests
    print("\n" + "="*50)
    custom_success = run_custom_e2e_runner()
    
    # Generate summary
    print("\n" + "="*50)
    overall_success = generate_summary_report(pytest_success, custom_success)
    
    print(f"⏰ Completed at: {datetime.now()}")
    
    # Exit with appropriate code
    sys.exit(0 if overall_success else 1)

if __name__ == "__main__":
    main()
