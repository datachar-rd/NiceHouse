# Amazon Location Service Setup Guide

This guide walks you through setting up Amazon Location Service for NiceHouse RD's maps and geocoding functionality.

## Overview

Amazon Location Service provides the mapping, geocoding, and routing capabilities for the NiceHouse RD platform. This setup is optimized for Dominican Republic addresses and locations.

## Prerequisites

1. **AWS Account**: You need an AWS account with appropriate permissions
2. **AWS CLI** (optional but recommended): For easier credential management
3. **Environment Configuration**: Proper environment variables set

## Step 1: Configure AWS Credentials

### Option A: Using AWS CLI (Recommended)
```bash
aws configure
```
Enter your:
- AWS Access Key ID
- AWS Secret Access Key  
- Default region (use `us-east-1` for best Dominican Republic coverage)
- Default output format (use `json`)

### Option B: Environment Variables
Add to your `.env` file:
```bash
AWS_ACCESS_KEY_ID=your-access-key-here
AWS_SECRET_ACCESS_KEY=your-secret-access-key-here
AWS_REGION=us-east-1
```

## Step 2: Configure Location Service Settings

Add these settings to your `.env` file:
```bash
# Amazon Location Service Settings
AWS_LOCATION_MAP_NAME=nicehouse-map
AWS_LOCATION_PLACE_INDEX=nicehouse-places
AWS_LOCATION_ROUTE_CALCULATOR=nicehouse-routes
AWS_LOCATION_REGION=us-east-1
```

## Step 3: Set Up IAM Permissions

Your AWS user/role needs the following permissions. You can use the provided IAM policy:

```bash
# Apply the IAM policy (replace YOUR-USER-NAME)
aws iam put-user-policy \
  --user-name YOUR-USER-NAME \
  --policy-name NiceHouseLocationServicePolicy \
  --policy-document file://scripts/location_service_iam_policy.json
```

### Required Permissions
- `geo:CreateMap`, `geo:CreatePlaceIndex`, `geo:CreateRouteCalculator`
- `geo:ListMaps`, `geo:ListPlaceIndexes`, `geo:ListRouteCalculators`
- `geo:SearchPlaceIndexForText`, `geo:SearchPlaceIndexForPosition`
- `geo:CalculateRoute`, `geo:GetMapTile`
- `geo:TagResource`, `geo:UntagResource`

## Step 4: Validate Configuration

Run the configuration validator:
```bash
python scripts/validate_location_config.py
```

This will check:
- ✅ All required environment variables are set
- ✅ Configuration structure is valid
- ✅ Settings are appropriate for Dominican Republic

## Step 5: Create Location Service Resources

Run the setup script to create the AWS resources:
```bash
python scripts/setup_location_service.py setup
```

This creates:
- **Map**: `nicehouse-map` - Optimized for Dominican Republic street display
- **Place Index**: `nicehouse-places` - For geocoding Dominican addresses
- **Route Calculator**: `nicehouse-routes` - For navigation within Dominican Republic

## Step 6: Test the Integration

Run the comprehensive test suite:
```bash
python scripts/test_location_service.py
```

This tests:
- ✅ Geocoding Dominican Republic addresses
- ✅ Reverse geocoding coordinates to addresses
- ✅ Route calculation between Dominican cities
- ✅ Place search (hospitals, schools, etc.)
- ✅ Caching and performance
- ✅ Dominican Republic specific validations

## Troubleshooting

### Common Issues

#### 1. "No module named 'boto3'"
```bash
pip install boto3 pydantic-settings
```

#### 2. "AccessDenied" or "UnauthorizedOperation"
- Check your AWS credentials are correct
- Verify IAM permissions are applied
- Ensure you're using the correct AWS region

#### 3. "ResourceNotFoundException"
- Run the setup script: `python scripts/setup_location_service.py setup`
- Check that resources were created in the correct region

#### 4. "Geocoding failed" or poor results
- Verify you're using Dominican Republic addresses
- Check that the place index was created with Esri data source
- Ensure coordinates are within Dominican Republic bounds

#### 5. "Route calculation failed"
- Verify both origin and destination are within Dominican Republic
- Check that the route calculator was created successfully
- Ensure coordinates are valid (latitude: 17.5-19.9, longitude: -72.0 to -68.3)

### Debugging Commands

Check if resources exist:
```bash
python scripts/setup_location_service.py check
```

Clean up resources (for testing):
```bash
python scripts/setup_location_service.py cleanup
```

Re-create resources:
```bash
python scripts/setup_location_service.py setup
```

## Dominican Republic Optimization

The Location Service is specifically configured for Dominican Republic:

### Geographic Coverage
- **Bounds**: Latitude 17.5-19.9, Longitude -72.0 to -68.3
- **Major Cities**: Santo Domingo, Santiago, Puerto Plata, La Romana
- **Regions**: All 31 provinces and the National District

### Address Formats Supported
- `"Santo Domingo, República Dominicana"`
- `"Santiago de los Caballeros, RD"`
- `"Calle El Conde, Zona Colonial, Santo Domingo"`
- `"Puerto Plata, Dominican Republic"`

### Points of Interest
- Hospitals and clinics
- Schools and universities  
- Banks and ATMs
- Supermarkets and shopping centers
- Gas stations
- Beaches and tourist attractions
- Government buildings
- Churches and religious sites

### Traffic Optimization
- Rush hour patterns for Santo Domingo and Santiago
- Holiday and weekend traffic considerations
- Tourist season adjustments for coastal areas

## Cost Considerations

Amazon Location Service pricing (as of 2024):
- **Geocoding**: ~$4 per 1,000 requests
- **Route Calculation**: ~$5 per 1,000 requests
- **Map Tiles**: ~$4 per 1,000 tile requests
- **Place Search**: ~$5 per 1,000 requests

### Cost Optimization Tips
1. **Caching**: Results are cached for 1 hour (geocoding) and 30 minutes (routes)
2. **Batching**: Use batch operations when possible
3. **Filtering**: Always filter by Dominican Republic to reduce irrelevant results
4. **Monitoring**: Set up CloudWatch alarms for usage monitoring

## Production Deployment

### Environment-Specific Settings
```bash
# Development
AWS_LOCATION_MAP_NAME=nicehouse-dev-map
AWS_LOCATION_PLACE_INDEX=nicehouse-dev-places
AWS_LOCATION_ROUTE_CALCULATOR=nicehouse-dev-routes

# Production  
AWS_LOCATION_MAP_NAME=nicehouse-prod-map
AWS_LOCATION_PLACE_INDEX=nicehouse-prod-places
AWS_LOCATION_ROUTE_CALCULATOR=nicehouse-prod-routes
```

### Security Best Practices
1. Use IAM roles instead of access keys in production
2. Enable CloudTrail logging for Location Service API calls
3. Set up resource-based policies for fine-grained access control
4. Monitor usage with CloudWatch metrics

### High Availability
- Location Service is automatically highly available within a region
- Consider multi-region deployment for disaster recovery
- Implement circuit breakers for API failures
- Use exponential backoff for retries

## Support

For issues specific to this integration:
1. Check the troubleshooting section above
2. Run the diagnostic scripts
3. Review CloudWatch logs for detailed error messages
4. Consult AWS Location Service documentation

For Dominican Republic specific mapping issues:
1. Verify address format matches local conventions
2. Check coordinate bounds are within Dominican Republic
3. Test with known good addresses (e.g., "Santo Domingo, RD")
4. Consider using local address validation services for complex addresses