# Analytics Dashboard Components

This directory contains the analytics dashboard components for the NiceHouse web application. These components provide comprehensive analytics and reporting functionality for property performance, user engagement, and market insights.

## Components

### AnalyticsDashboard
The main dashboard component that orchestrates all analytics displays.

```tsx
import { AnalyticsDashboard } from '@/components/analytics'

<AnalyticsDashboard 
  userId="user-123" 
  isAdmin={false} 
/>
```

**Props:**
- `userId` (optional): User ID for user-specific analytics
- `isAdmin` (optional): Whether the user has admin privileges

### PropertyPerformanceChart
Displays property performance metrics with interactive charts.

```tsx
import { PropertyPerformanceChart } from '@/components/analytics'

<PropertyPerformanceChart 
  propertyId="prop-123"
  showPropertySelector={true}
/>
```

**Props:**
- `propertyId` (optional): Specific property to analyze
- `showPropertySelector` (optional): Whether to show property selection dropdown

### UserEngagementMetrics
Shows user engagement analytics including device usage, activity patterns, and behavioral insights.

```tsx
import { UserEngagementMetrics } from '@/components/analytics'

<UserEngagementMetrics userId="user-123" />
```

**Props:**
- `userId` (optional): User ID to analyze

### MarketInsightsDisplay
Displays market trends, pricing data, and comparative analytics.

```tsx
import { MarketInsightsDisplay } from '@/components/analytics'

<MarketInsightsDisplay />
```

### AnalyticsExportModal
Modal for exporting analytics data in various formats.

```tsx
import { AnalyticsExportModal } from '@/components/analytics'

<AnalyticsExportModal 
  isOpen={showModal}
  onClose={() => setShowModal(false)}
/>
```

**Props:**
- `isOpen`: Whether the modal is visible
- `onClose`: Callback when modal is closed

## Features

### Charts and Visualizations
- Line and bar charts for trends
- Pie charts for distributions
- Geographic data visualization
- Interactive chart controls

### Data Export
- CSV, Excel, and JSON formats
- Background processing for large exports
- Download progress tracking

### Real-time Updates
- Automatic data refresh
- Loading states and error handling
- Responsive design for all devices

### Market Intelligence
- Price trend analysis
- Property type distribution
- Geographic performance data
- Competitive benchmarking

## API Integration

The components integrate with the analytics API endpoints:

- `GET /analytics/dashboard/summary` - Dashboard overview
- `GET /analytics/properties/{id}/performance` - Property metrics
- `GET /analytics/users/{id}/engagement` - User behavior
- `GET /analytics/market/insights` - Market data
- `POST /analytics/export` - Data export

## Dependencies

- `recharts` - Chart library
- `@radix-ui/react-*` - UI primitives
- `lucide-react` - Icons
- `tailwindcss` - Styling

## Testing

Each component includes comprehensive test coverage:

```bash
npm test -- --testPathPattern=analytics
```

## Usage Examples

### Basic Dashboard
```tsx
export default function DashboardPage() {
  return (
    <div className="container mx-auto py-8">
      <AnalyticsDashboard />
    </div>
  )
}
```

### Property Owner Dashboard
```tsx
export default function PropertyOwnerDashboard({ userId }: { userId: string }) {
  return (
    <div className="space-y-6">
      <h1>Property Performance</h1>
      <PropertyPerformanceChart showPropertySelector={true} />
      <UserEngagementMetrics userId={userId} />
    </div>
  )
}
```

### Admin Analytics
```tsx
export default function AdminAnalytics() {
  return (
    <div className="space-y-6">
      <AnalyticsDashboard isAdmin={true} />
      <MarketInsightsDisplay />
    </div>
  )
}
```

## Customization

### Styling
Components use Tailwind CSS classes and can be customized via:
- CSS custom properties
- Tailwind configuration
- Component prop overrides

### Data Sources
Mock data is provided for development. In production, components will:
- Fetch real data from analytics APIs
- Handle authentication and permissions
- Provide real-time updates

### Localization
Components support Dominican Republic market specifics:
- Currency formatting (USD)
- Date/time formatting
- Geographic data (Dominican cities/provinces)
- Spanish language support ready