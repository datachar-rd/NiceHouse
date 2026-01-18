'use client'

import { useState } from 'react'
import { Calendar } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { formatCurrencyDOP, type AmortizationEntry } from '@/lib/utils/mortgage'

interface AmortizationDialogProps {
  schedule: AmortizationEntry[]
  currency: 'DOP' | 'USD'
  monthlyPI: number
  monthlyPITI: number
  totalInterest: number
  totalInsurance: number
}

export function AmortizationDialog({
  schedule,
  currency,
  monthlyPI,
  monthlyPITI,
  totalInterest,
  totalInsurance,
}: AmortizationDialogProps) {
  const [open, setOpen] = useState(false)

  const formatDate = (date: Date) => {
    return new Intl.DateTimeFormat('es-DO', {
      month: 'short',
      year: 'numeric',
    }).format(date)
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          variant="outline"
          className="w-full rounded-xl border-slate-200 dark:border-slate-700 hover:border-primary hover:bg-primary/5"
        >
          <Calendar className="w-4 h-4 mr-2 text-primary" />
          Tabla de Amortización
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-5xl max-h-[85vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <DialogTitle className="text-xl font-bold">
            Tabla de Amortización del Préstamo
          </DialogTitle>
          <DialogDescription className="sr-only">
            Desglose mensual de tus pagos hipotecarios incluyendo capital, interés y seguro.
          </DialogDescription>
          {/* Summary stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4">
            <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/20">
              <p className="text-xs font-bold uppercase text-emerald-600 dark:text-emerald-400">
                Cuota Mensual
              </p>
              <p className="text-lg font-black text-emerald-700 dark:text-emerald-300">
                {formatCurrencyDOP(monthlyPITI, currency)}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
              <p className="text-xs font-bold uppercase text-slate-500">
                P+I Mensual
              </p>
              <p className="text-lg font-black text-slate-900 dark:text-white">
                {formatCurrencyDOP(monthlyPI, currency)}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/20">
              <p className="text-xs font-bold uppercase text-rose-600 dark:text-rose-400">
                Total Intereses
              </p>
              <p className="text-lg font-black text-rose-700 dark:text-rose-300">
                {formatCurrencyDOP(totalInterest, currency)}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-blue-50 dark:bg-blue-950/20">
              <p className="text-xs font-bold uppercase text-blue-600 dark:text-blue-400">
                Total Seguro
              </p>
              <p className="text-lg font-black text-blue-700 dark:text-blue-300">
                {formatCurrencyDOP(totalInsurance, currency)}
              </p>
            </div>
          </div>
        </DialogHeader>

        <div className="flex-1 overflow-auto mt-4 rounded-xl border border-slate-200 dark:border-slate-800">
          <div className="min-w-[900px]">
            <table className="w-full">
              <thead className="sticky top-0 bg-slate-50 dark:bg-slate-900 z-10">
                <tr className="border-b border-slate-200 dark:border-slate-800">
                  <th className="px-3 py-3 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
                    #
                  </th>
                  <th className="px-3 py-3 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
                    Fecha
                  </th>
                  <th className="px-3 py-3 text-right text-xs font-bold uppercase tracking-wider text-slate-500">
                    Balance
                  </th>
                  <th className="px-3 py-3 text-right text-xs font-bold uppercase tracking-wider text-slate-500">
                    P+I
                  </th>
                  <th className="px-3 py-3 text-right text-xs font-bold uppercase tracking-wider text-rose-500">
                    Interés
                  </th>
                  <th className="px-3 py-3 text-right text-xs font-bold uppercase tracking-wider text-emerald-500">
                    Capital
                  </th>
                  <th className="px-3 py-3 text-right text-xs font-bold uppercase tracking-wider text-slate-500">
                    Seguro
                  </th>
                  <th className="px-3 py-3 text-right text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-white">
                    Total
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {schedule.map((entry, idx) => (
                  <tr
                    key={entry.month}
                    className={`hover:bg-slate-50 dark:hover:bg-slate-900/50 transition-colors ${
                      idx % 12 === 0 ? 'bg-primary/5' : ''
                    }`}
                  >
                    <td className="px-3 py-2 text-sm font-medium text-slate-600 dark:text-slate-400">
                      {entry.month}
                    </td>
                    <td className="px-3 py-2 text-sm text-slate-900 dark:text-slate-100">
                      {formatDate(entry.date)}
                    </td>
                    <td className="px-3 py-2 text-sm text-right font-mono text-slate-600 dark:text-slate-400">
                      {formatCurrencyDOP(entry.openingBalance, currency)}
                    </td>
                    <td className="px-3 py-2 text-sm text-right font-mono text-slate-900 dark:text-slate-100">
                      {formatCurrencyDOP(entry.payment, currency)}
                    </td>
                    <td className="px-3 py-2 text-sm text-right font-mono text-rose-600 dark:text-rose-400">
                      {formatCurrencyDOP(entry.interest, currency)}
                    </td>
                    <td className="px-3 py-2 text-sm text-right font-mono text-emerald-600 dark:text-emerald-400">
                      {formatCurrencyDOP(entry.principal, currency)}
                    </td>
                    <td className="px-3 py-2 text-sm text-right font-mono text-slate-600 dark:text-slate-400">
                      {formatCurrencyDOP(entry.insurance, currency)}
                    </td>
                    <td className="px-3 py-2 text-sm text-right font-mono font-bold text-slate-900 dark:text-white">
                      {formatCurrencyDOP(entry.totalPayment, currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
