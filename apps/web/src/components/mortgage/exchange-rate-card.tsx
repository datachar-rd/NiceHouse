'use client'

import { useEffect, useState } from 'react'
import { RefreshCw, TrendingUp } from 'lucide-react'
import { fetchExchangeRate, type ExchangeRate } from '@/lib/api/exchange-rate'

interface ExchangeRateCardProps {
  show: boolean // Only show when currency is USD
  onRateLoaded?: (rate: ExchangeRate) => void // Callback to share rate with parent
}

export function ExchangeRateCard({ show, onRateLoaded }: ExchangeRateCardProps) {
  const [rate, setRate] = useState<ExchangeRate | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (show) {
      loadRate()
    }
  }, [show])

  const loadRate = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchExchangeRate()
      setRate(data)
      // Notify parent of the loaded rate
      onRateLoaded?.(data)
    } catch {
      setError('No se pudo obtener la tasa de cambio')
    } finally {
      setLoading(false)
    }
  }

  if (!show) return null

  return (
    <div className="mortgage-exchange-card">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-primary/15 flex items-center justify-center">
            <TrendingUp className="w-4 h-4 text-primary" />
          </div>
          <span className="text-xs font-bold uppercase text-primary">
            Tasa de Cambio USD/DOP
          </span>
        </div>
        <button
          onClick={loadRate}
          disabled={loading}
          className="p-2 rounded-lg hover:bg-primary/10 transition-colors"
          aria-label="Actualizar tasa de cambio"
        >
          <RefreshCw className={`w-4 h-4 text-primary ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {error ? (
        <p className="text-xs text-red-500">{error}</p>
      ) : rate ? (
        <div className="flex gap-6">
          <div>
            <p className="text-xs text-muted-foreground mb-1">Compra</p>
            <p className="text-xl font-bold text-foreground">
              RD${rate.buy_rate.toFixed(2)}
            </p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground mb-1">Venta</p>
            <p className="text-xl font-bold text-primary">
              RD${rate.sell_rate.toFixed(2)}
            </p>
          </div>
        </div>
      ) : loading ? (
        <p className="text-xs text-muted-foreground">Cargando...</p>
      ) : null}

      {rate && (
        <p className="text-[10px] text-muted-foreground mt-3">
          Fuente: {rate.source} | {rate.date}
        </p>
      )}
    </div>
  )
}
