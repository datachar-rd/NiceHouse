"use client"

import { useState } from 'react'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { 
  Shield, 
  BarChart3, 
  Clock, 
  Users, 
  FileText,
  AlertTriangle
} from 'lucide-react'

import { VerificationDashboard } from './verification-dashboard'
import { VerificationAnalytics } from './verification-analytics'
import { VerificationAuditTrail } from './verification-audit-trail'

interface AdminPanelStats {
  pendingReviews: number
  overdueVerifications: number
  todayApprovals: number
  todayRejections: number
  slaCompliance: number
}

export function VerificationAdminPanel() {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [stats, setStats] = useState<AdminPanelStats>({
    pendingReviews: 0,
    overdueVerifications: 0,
    todayApprovals: 0,
    todayRejections: 0,
    slaCompliance: 0
  })

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Shield className="w-8 h-8 text-blue-600" />
            Panel de Administración - Verificaciones
          </h1>
          <p className="text-gray-600 mt-1">
            Herramientas completas para la gestión y supervisión del sistema de verificación
          </p>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Pendientes de Revisión</p>
                <p className="text-2xl font-bold">{stats.pendingReviews}</p>
              </div>
              <Users className="w-8 h-8 text-blue-500" />
            </div>
            {stats.pendingReviews > 10 && (
              <Badge variant="destructive" className="mt-2">
                Atención Requerida
              </Badge>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Verificaciones Vencidas</p>
                <p className="text-2xl font-bold">{stats.overdueVerifications}</p>
              </div>
              <AlertTriangle className="w-8 h-8 text-red-500" />
            </div>
            {stats.overdueVerifications > 0 && (
              <Badge variant="destructive" className="mt-2">
                Urgente
              </Badge>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Aprobadas Hoy</p>
                <p className="text-2xl font-bold">{stats.todayApprovals}</p>
              </div>
              <FileText className="w-8 h-8 text-green-500" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Rechazadas Hoy</p>
                <p className="text-2xl font-bold">{stats.todayRejections}</p>
              </div>
              <FileText className="w-8 h-8 text-red-500" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Cumplimiento SLA</p>
                <p className="text-2xl font-bold">{stats.slaCompliance.toFixed(1)}%</p>
              </div>
              <BarChart3 className="w-8 h-8 text-purple-500" />
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
              <div 
                className={`h-2 rounded-full ${
                  stats.slaCompliance >= 95 ? 'bg-green-500' :
                  stats.slaCompliance >= 85 ? 'bg-yellow-500' : 'bg-red-500'
                }`}
                style={{ width: `${stats.slaCompliance}%` }}
              />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="dashboard" className="flex items-center gap-2">
            <Users className="w-4 h-4" />
            Panel de Revisión
          </TabsTrigger>
          <TabsTrigger value="analytics" className="flex items-center gap-2">
            <BarChart3 className="w-4 h-4" />
            Analytics y Reportes
          </TabsTrigger>
          <TabsTrigger value="audit" className="flex items-center gap-2">
            <Clock className="w-4 h-4" />
            Historial de Auditoría
          </TabsTrigger>
        </TabsList>

        <TabsContent value="dashboard" className="mt-6">
          <VerificationDashboard />
        </TabsContent>

        <TabsContent value="analytics" className="mt-6">
          <VerificationAnalytics />
        </TabsContent>

        <TabsContent value="audit" className="mt-6">
          <VerificationAuditTrail showFilters={true} />
        </TabsContent>
      </Tabs>

      {/* Help and Documentation */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="w-5 h-5" />
            Ayuda y Documentación
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 border border-gray-200 rounded-lg">
              <h4 className="font-semibold mb-2">Guía de Revisión</h4>
              <p className="text-sm text-gray-600 mb-3">
                Aprende las mejores prácticas para revisar verificaciones de identidad.
              </p>
              <a href="#" className="text-blue-600 hover:text-blue-800 text-sm font-medium">
                Ver Guía →
              </a>
            </div>
            
            <div className="p-4 border border-gray-200 rounded-lg">
              <h4 className="font-semibold mb-2">Políticas de Cumplimiento</h4>
              <p className="text-sm text-gray-600 mb-3">
                Revisa las políticas y regulaciones aplicables en República Dominicana.
              </p>
              <a href="#" className="text-blue-600 hover:text-blue-800 text-sm font-medium">
                Ver Políticas →
              </a>
            </div>
            
            <div className="p-4 border border-gray-200 rounded-lg">
              <h4 className="font-semibold mb-2">Soporte Técnico</h4>
              <p className="text-sm text-gray-600 mb-3">
                Contacta al equipo técnico para resolver problemas o dudas.
              </p>
              <a href="#" className="text-blue-600 hover:text-blue-800 text-sm font-medium">
                Contactar Soporte →
              </a>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}