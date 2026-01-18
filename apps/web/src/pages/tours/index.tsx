import { useState } from 'react'
import { TourRequestModal } from '@/components/tours/tour-request-modal'
import { TourManagementDashboard } from '@/components/tours/tour-management-dashboard'
import { TourHistory } from '@/components/tours/tour-history'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

export default function ToursPage() {
  const [showRequestModal, setShowRequestModal] = useState(false)
  const [activeTab, setActiveTab] = useState('management')

  const handleTourRequest = async (tourData: any) => {
    console.log('Tour requested:', tourData)
    // This would typically trigger a refresh of the management dashboard
  }

  return (
    <div className="container mx-auto py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">Tours</h1>
        <p className="text-gray-600">Gestiona tus tours y solicitudes</p>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="management">Gestión de Tours</TabsTrigger>
          <TabsTrigger value="history">Mi Historial</TabsTrigger>
        </TabsList>

        <TabsContent value="management" className="mt-6">
          <div className="mb-4">
            <Button onClick={() => setShowRequestModal(true)}>
              Solicitar Nuevo Tour
            </Button>
          </div>
          <TourManagementDashboard />
        </TabsContent>

        <TabsContent value="history" className="mt-6">
          <TourHistory />
        </TabsContent>
      </Tabs>

      <TourRequestModal
        isOpen={showRequestModal}
        onClose={() => setShowRequestModal(false)}
        propertyId="example-property-id"
        propertyTitle="Ejemplo de Propiedad"
        propertyAddress="Calle Ejemplo #123, Santo Domingo"
        onSubmit={handleTourRequest}
      />
    </div>
  )
}
