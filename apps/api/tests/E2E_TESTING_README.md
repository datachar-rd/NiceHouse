# E2E Integration Testing Guide

## Overview

This document describes the comprehensive End-to-End (E2E) integration testing suite for NiceHouse RD's Fase 2 core features. The tests validate complete user journeys across all system components including maps, tours, chat, verification, and notifications.

## Test Coverage

### 🎯 Complete User Journeys
- **Property Search to Tour Booking**: Full flow from search to scheduled tour
- **Chat Integration**: Real-time messaging with tour scheduling
- **Notification Delivery**: Multi-channel notifications (Push, WhatsApp, In-app)
- **Verification Workflow**: Document processing with Dominican cédula validation

### 🔧 System Integration Tests
- **Maps Service**: Amazon Location Service integration
- **WebSocket Communication**: Real-time chat and notifications
- **External APIs**: Firebase, WhatsApp Business, AWS services
- **Database Operations**: Multi-table transactions and consistency

### 📊 Performance Tests
- **Concurrent Users**: System behavior under load
- **Large Datasets**: Performance with 100+ properties
- **Document Processing**: Large file handling
- **Real-time Features**: WebSocket connection limits

## Test Structure

```
apps/api/tests/
├── test_e2e_user_journey.py          # Main user journey tests
├── test_notification_integration.py   # Notification system tests
├── test_verification_integration_e2e.py # Verification workflow tests
├── test_e2e_runner.py                # Test orchestration
├── conftest_e2e.py                   # Test configuration and fixtures
├── fixtures/                         # Test data and sample documents
│   ├── create_sample_documents.py    # Generate sample cédula images
│   ├── sample_cedula_front.jpg       # Sample document front
│   ├── sample_cedula_back.jpg        # Sample document back
│   └── sample_selfie.jpg             # Sample selfie image
└── E2E_TESTING_README.md             # This documentation
```

## Prerequisites

### System Requirements
- Python 3.8+
- PostgreSQL with PostGIS extension
- Redis server
- ElasticSearch (optional, for analytics tests)

### Python Dependencies
```bash
pip install pytest pytest-asyncio httpx sqlalchemy[asyncio] 
pip install fastapi pillow redis elasticsearch
pip install pytest-cov pytest-html pytest-xdist
```

### Environment Setup
```bash
# Test database
export DATABASE_URL="postgresql+asyncpg://test:test@localhost:5432/nicehouse_test"

# Redis for caching and queues
export REDIS_URL="redis://localhost:6379/1"

# Test AWS credentials (for mocking)
export AWS_ACCESS_KEY_ID="test-access-key"
export AWS_SECRET_ACCESS_KEY="test-secret-key"
export S3_BUCKET_NAME="test-bucket"

# Test external service tokens
export FIREBASE_PROJECT_ID="test-project"
export WHATSAPP_API_TOKEN="test-whatsapp-token"
```

## Running Tests

### Quick Start
```bash
# Run all E2E tests
cd apps/api
python run_e2e_tests.py
```

### Individual Test Suites
```bash
# Run specific test file
pytest tests/test_e2e_user_journey.py -v

# Run notification tests only
pytest tests/test_notification_integration.py -v

# Run verification tests only
pytest tests/test_verification_integration_e2e.py -v
```

### Advanced Options
```bash
# Run with coverage report
pytest tests/ --cov=app --cov-report=html

# Run specific test method
pytest tests/test_e2e_user_journey.py::TestCompleteUserJourney::test_complete_property_search_to_tour_booking_flow -v

# Run tests in parallel
pytest tests/ -n 4

# Run with detailed output
pytest tests/ -v --tb=long --durations=10
```

### Custom Test Runner
```bash
# Run custom E2E orchestrator
python tests/test_e2e_runner.py

# Run specific suite
python tests/test_e2e_runner.py --suite user_journey

# Generate detailed report
python tests/test_e2e_runner.py --output e2e-report.json --verbose
```

## Test Scenarios

### 1. Complete User Journey Test
**Scenario**: User searches for properties, contacts owner, schedules tour
```python
async def test_complete_property_search_to_tour_booking_flow():
    # 1. Search properties by location
    # 2. View property details
    # 3. Contact property owner via chat
    # 4. Schedule tour (presencial/virtual)
    # 5. Receive confirmation notifications
    # 6. Complete tour and leave feedback
    # 7. Verify analytics tracking
```

### 2. Real-time Chat Integration
**Scenario**: Real-time messaging with tour scheduling integration
```python
async def test_chat_to_tour_scheduling_flow():
    # 1. Start chat conversation
    # 2. Exchange messages via WebSocket
    # 3. Schedule tour from chat
    # 4. Verify system messages
    # 5. Test typing indicators
```

### 3. Multi-channel Notifications
**Scenario**: Notifications delivered via Push, WhatsApp, and In-app
```python
async def test_multi_channel_notification_delivery():
    # 1. Configure notification preferences
    # 2. Trigger notification event
    # 3. Verify delivery across all channels
    # 4. Test notification tracking
    # 5. Validate user preferences respected
```

### 4. Document Verification Workflow
**Scenario**: Complete Dominican cédula verification process
```python
async def test_complete_cedula_verification_workflow():
    # 1. Start verification process
    # 2. Upload cédula front and back
    # 3. Upload selfie photo
    # 4. Process OCR and face matching
    # 5. Handle manual review if needed
    # 6. Update user verification status
    # 7. Send confirmation notification
```

## Mock Services

The tests use comprehensive mocking for external services:

### AWS Services
```python
# S3 file uploads
mock_s3.upload_file.return_value = "https://s3.amazonaws.com/bucket/file.jpg"

# Textract OCR
mock_ocr.extract_cedula_data.return_value = {
    "document_number": "00112345678",
    "full_name": "JUAN CARLOS RODRIGUEZ",
    "confidence_score": 0.95
}

# Location Service
mock_location.geocode.return_value = {
    "lat": 18.4861, "lng": -69.9312,
    "address": "Piantini, Santo Domingo"
}
```

### External APIs
```python
# Firebase Cloud Messaging
mock_firebase.send_push_notification.return_value = {"success": True}

# WhatsApp Business API
mock_whatsapp.send_message.return_value = {"success": True}
```

## Test Data

### Sample Documents
The tests use generated sample Dominican cédula images:
- **Front**: Contains personal information, photo placeholder
- **Back**: Contains address and voting information
- **Selfie**: Simple face representation for matching tests

### Test Users
```python
# Regular user
test_user = {
    "email": "testuser@example.com",
    "full_name": "Test User",
    "phone": "+18091234567"
}

# Property owner (verified)
property_owner = {
    "email": "owner@example.com", 
    "full_name": "Property Owner",
    "is_verified": True,
    "verification_level": "full"
}
```

### Test Properties
```python
test_property = {
    "title": "Apartamento en Piantini",
    "price": 150000,
    "location": {"lat": 18.4861, "lng": -69.9312},
    "property_type": "apartment",
    "bedrooms": 2,
    "bathrooms": 2
}
```

## Performance Benchmarks

### Expected Performance Metrics
- **Property Search**: < 2 seconds for 100 properties
- **Chat Message Delivery**: < 500ms via WebSocket
- **Document Upload**: < 30 seconds for 5MB files
- **Notification Delivery**: < 5 seconds for bulk notifications
- **Verification Processing**: < 60 seconds end-to-end

### Load Testing
```python
# Concurrent users test
async def test_concurrent_user_interactions():
    # Simulate 10 concurrent users
    # Each performs complete user journey
    # Verify system stability and performance
```

## Troubleshooting

### Common Issues

**Database Connection Errors**
```bash
# Ensure test database exists
createdb nicehouse_test
psql nicehouse_test -c "CREATE EXTENSION postgis;"
```

**Redis Connection Errors**
```bash
# Start Redis server
redis-server --port 6379
```

**Missing Sample Documents**
```bash
# Generate sample documents
cd apps/api
python tests/fixtures/create_sample_documents.py
```

**Import Errors**
```bash
# Ensure app directory is in Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### Debug Mode
```bash
# Run tests with debug output
pytest tests/ -v -s --log-cli-level=DEBUG

# Run single test with pdb
pytest tests/test_e2e_user_journey.py::test_method -v -s --pdb
```

## Continuous Integration

### GitHub Actions Example
```yaml
name: E2E Integration Tests

on: [push, pull_request]

jobs:
  e2e-tests:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgis/postgis:13-3.1
        env:
          POSTGRES_PASSWORD: test
          POSTGRES_DB: nicehouse_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:6
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    
    - name: Install dependencies
      run: |
        pip install -r requirements-dev.txt
    
    - name: Run E2E tests
      run: |
        cd apps/api
        python run_e2e_tests.py
      env:
        DATABASE_URL: postgresql+asyncpg://postgres:test@localhost:5432/nicehouse_test
        REDIS_URL: redis://localhost:6379/1
    
    - name: Upload test results
      uses: actions/upload-artifact@v2
      if: always()
      with:
        name: test-results
        path: |
          apps/api/test-results.xml
          apps/api/htmlcov/
          apps/api/e2e-report-*.json
```

## Reporting

### Test Reports Generated
1. **JUnit XML**: `test-results.xml` for CI integration
2. **HTML Coverage**: `htmlcov/index.html` for coverage analysis
3. **E2E Report**: `e2e-report-TIMESTAMP.json` for detailed results
4. **Performance Metrics**: Included in E2E report

### Report Analysis
```bash
# View coverage report
open htmlcov/index.html

# Analyze E2E report
python -c "
import json
with open('e2e-report-*.json') as f:
    report = json.load(f)
    print(f'Success Rate: {report[\"summary\"][\"success_rate\"]:.1f}%')
    print(f'Total Duration: {report[\"summary\"][\"total_duration\"]:.2f}s')
"
```

## Best Practices

### Test Organization
- Group related tests in classes
- Use descriptive test method names
- Include docstrings explaining test scenarios
- Separate setup/teardown logic into fixtures

### Data Management
- Use factories for test data creation
- Clean up test data after each test
- Use transactions for database isolation
- Mock external services consistently

### Performance Considerations
- Run expensive tests in separate suite
- Use parallel execution for independent tests
- Monitor test execution time
- Set appropriate timeouts

### Maintenance
- Update tests when features change
- Review and update mock responses
- Keep test documentation current
- Monitor test reliability metrics

## Contributing

When adding new E2E tests:

1. **Follow naming conventions**: `test_feature_scenario_description`
2. **Include comprehensive assertions**: Verify all expected outcomes
3. **Use appropriate fixtures**: Leverage existing test infrastructure
4. **Document test scenarios**: Clear docstrings and comments
5. **Consider performance impact**: Optimize for reasonable execution time
6. **Test error conditions**: Include negative test cases
7. **Update documentation**: Keep this README current

## Support

For questions or issues with E2E testing:

1. Check this documentation first
2. Review existing test examples
3. Check CI logs for common patterns
4. Create detailed issue reports with:
   - Test command used
   - Full error output
   - Environment details
   - Steps to reproduce