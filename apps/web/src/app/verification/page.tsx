'use client'

import { VerificationWizard } from '@/components/verification/verification-wizard'

export default function VerificationPage() {
  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <VerificationWizard 
        onComplete={() => {
          // Redirect to dashboard or profile
          window.location.href = '/profile'
        }}
        onCancel={() => {
          // Go back to previous page
          window.history.back()
        }}
      />
    </div>
  )
}