"use client"

import { Card, CardContent } from '@/components/ui/card'
import { LucideIcon } from 'lucide-react'

interface VerificationStatsCardProps {
  title: string
  value: string | number
  icon: LucideIcon
  trend?: string
  urgent?: boolean
}

export function VerificationStatsCard({ 
  title, 
  value, 
  icon: Icon, 
  trend, 
  urgent = false 
}: VerificationStatsCardProps) {
  return (
    <Card className={urgent ? 'border-red-200 bg-red-50' : ''}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className={`text-sm font-medium ${urgent ? 'text-red-600' : 'text-gray-600'}`}>
              {title}
            </p>
            <p className={`text-2xl font-bold ${urgent ? 'text-red-900' : 'text-gray-900'}`}>
              {value}
            </p>
            {trend && (
              <p className={`text-xs mt-1 ${
                urgent ? 'text-red-600' : 
                trend.startsWith('+') ? 'text-green-600' : 
                trend.startsWith('-') ? 'text-red-600' : 
                'text-gray-500'
              }`}>
                {trend}
              </p>
            )}
          </div>
          <div className={`p-3 rounded-full ${
            urgent ? 'bg-red-100' : 'bg-gray-100'
          }`}>
            <Icon className={`w-6 h-6 ${urgent ? 'text-red-600' : 'text-gray-600'}`} />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}