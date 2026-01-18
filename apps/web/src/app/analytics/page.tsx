'use client'

import React from 'react'
import { AnalyticsDashboard } from '@/components/analytics'

export default function AnalyticsPage() {
  // In a real app, you would get the user ID from your auth system
  const userId = 'current-user-id'
  const isAdmin = false // This would come from your auth/user context

  return (
    <div className="container mx-auto py-8">
      <AnalyticsDashboard userId={userId} isAdmin={isAdmin} />
    </div>
  )
}