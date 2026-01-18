# Tour Management Components

This directory contains the tour management UI components for the NiceHouse RD web application. These components implement the tour scheduling, management, and feedback functionality as specified in the Fase 2 requirements.

## Components

### TourRequestModal

A modal component for requesting tours of properties.

**Features:**
- Tour type selection (presencial/virtual)
- Calendar integration with date restrictions
- Time slot selection with availability checking
- Contact information collection
- Form validation
- Integration with Amazon Location Service for availability

**Props:**
```typescript
interface TourRequestModalProps {
  isOpen: boolean;
  onClose: () => void;
  propertyId: string;
  propertyTitle: string;
  propertyAddress: string;
  onSubmit: (tourData: any) => void;
}
```

**Usage:**
```tsx
<TourRequestModal
  isOpen={showModal}
  onClose={() => setShowModal(false)}
  propertyId="property-123"
  propertyTitle="Beautiful House in Piantini"
  propertyAddress="Calle Principal #123, Piantini"
  onSubmit={handleTourRequest}
/>
```

### TourManagementDashboard

A dashboard component for property owners to manage tour requests.

**Features:**
- Tabbed interface for different tour statuses
- Tour confirmation with notes and meeting links
- Tour cancellation with reason tracking
- Tour completion marking
- Real-time status updates
- Date badges for upcoming tours

**Props:**
```typescript
interface TourManagementDashboardProps {
  initialTours?: Tour[];
  onRefresh?: () => void;
}
```

**Usage:**
```tsx
<TourManagementDashboard
  initialTours={tours}
  onRefresh={loadTours}
/>
```

### TourHistory

A component for users to view their tour history and provide feedback.

**Features:**
- Tour history with filtering and search
- Feedback submission for completed tours
- Star ratings for property and tour experience
- Interest level tracking
- Feedback viewing for submitted reviews
- Status-based filtering

**Props:**
```typescript
interface TourHistoryProps {
  initialTours?: TourHistoryItem[];
  onRefresh?: () => void;
}
```

**Usage:**
```tsx
<TourHistory
  initialTours={myTours}
  onRefresh={loadMyTours}
/>
```

## API Integration

The components integrate with the following API endpoints:

- `POST /tours/request` - Request a new tour
- `GET /tours/my` - Get user's tour requests
- `GET /tours/property-tours` - Get tours for owned properties
- `PATCH /tours/{id}/confirm` - Confirm a tour
- `PATCH /tours/{id}/cancel` - Cancel a tour
- `PATCH /tours/{id}/complete` - Mark tour as completed
- `POST /tours/{id}/feedback` - Submit tour feedback
- `GET /tours/availability` - Get availability for scheduling

## Features Implemented

### ✅ Calendar Integration
- Date picker with business rules
- Weekend restrictions for presencial tours
- Future date limitations (30 days max)
- Time slot availability checking

### ✅ Tour Confirmation Flow
- Owner notes for confirmed tours
- Meeting link generation for virtual tours
- Automatic notifications (integrated with notification system)

### ✅ Tour Cancellation Flow
- Cancellation reason tracking
- Automatic notifications to both parties
- Status updates

### ✅ Feedback System
- Property and tour ratings (1-5 stars)
- Interest level tracking
- Text feedback for both property and tour experience
- Feedback viewing for completed reviews

### ✅ Real-time Updates
- Status badges with date indicators
- Automatic refresh after actions
- Toast notifications for user feedback

## Testing

The components include comprehensive test suites:

- `tour-request-modal.test.tsx` - Tests for tour request functionality
- `tour-management-dashboard.test.tsx` - Tests for tour management features
- `tour-history.test.tsx` - Tests for tour history and feedback

Run tests with:
```bash
npm test -- --testPathPattern=tours
```

## Styling

Components use Tailwind CSS with the following design system:

- **Colors**: Primary blue theme with status-specific colors
- **Typography**: Consistent font sizes and weights
- **Spacing**: Standard Tailwind spacing scale
- **Components**: Radix UI primitives with custom styling

## Accessibility

All components follow accessibility best practices:

- Proper ARIA labels and roles
- Keyboard navigation support
- Screen reader compatibility
- Focus management in modals
- Color contrast compliance

## Business Rules

### Tour Scheduling
- Presencial tours: Monday-Friday only
- Virtual tours: Any day of the week
- Time slots: 9:00 AM - 6:00 PM (30-minute intervals)
- Maximum 30 days in advance
- Minimum 2 hours notice

### Tour Status Flow
1. **Pending** - Initial request state
2. **Confirmed** - Owner has confirmed the tour
3. **Completed** - Tour has been completed
4. **Cancelled** - Tour has been cancelled by either party

### Feedback Requirements
- Only available for completed tours
- Property rating (1-5 stars) - required
- Tour rating (1-5 stars) - required
- Interest level (high/medium/low/none) - required
- Text feedback - optional

## Integration Points

### With Property System
- Property information display
- Owner contact integration
- Property image display

### With Notification System
- Tour confirmation notifications
- Reminder notifications
- Cancellation notifications

### With User System
- User authentication
- Contact information
- Verification status display

### With Analytics System
- Tour completion tracking
- Feedback analytics
- Performance metrics

## Future Enhancements

- Video call integration for virtual tours
- Calendar sync (Google Calendar, Outlook)
- SMS notifications
- Tour recording capabilities
- Advanced scheduling with recurring availability
- Multi-language support
- Mobile app integration