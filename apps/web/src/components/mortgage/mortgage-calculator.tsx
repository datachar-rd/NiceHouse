'use client'

import { useState, useMemo, useCallback } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import {
  Calculator,
  DollarSign,
  Percent,
  Clock,
  TrendingUp,
  Info,
} from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'

import {
  mortgageCalculatorSchema,
  defaultMortgageValues,
  IPI_ANNUAL_RATE_PERCENT,
  IPI_EXEMPTION_THRESHOLD_DOP,
  TRANSFER_TAX_RATE_PERCENT,
  type MortgageCalculatorValues,
} from './mortgage-calculator.schema'
import { type ExchangeRate } from '@/lib/api/exchange-rate'
import {
  calculateAmortizationSchedule,
  calculateLoanSummary,
  formatCurrencyDOP,
  type AmortizationEntry,
  type LoanSummary,
} from '@/lib/utils/mortgage'
import { AmortizationDialog } from './amortization-dialog'
import { ExchangeRateCard } from './exchange-rate-card'

interface MortgageCalculatorProps {
  propertyPrice: number
  currency: 'DOP' | 'USD'
}

export function MortgageCalculator({
  propertyPrice,
  currency,
}: MortgageCalculatorProps) {
  const [calculated, setCalculated] = useState(false)
  const [summary, setSummary] = useState<LoanSummary | null>(null)
  const [schedule, setSchedule] = useState<AmortizationEntry[]>([])
  const [exchangeRate, setExchangeRate] = useState<ExchangeRate | null>(null)

  const form = useForm<MortgageCalculatorValues>({
    resolver: zodResolver(mortgageCalculatorSchema),
    defaultValues: {
      ...defaultMortgageValues,
      propertyPrice,
      currency,
    },
  })

  const watchedValues = form.watch()

  const loanAmount = useMemo(() => {
    const downPayment =
      (watchedValues.downPaymentPercent / 100) * watchedValues.propertyPrice
    return watchedValues.propertyPrice - downPayment
  }, [watchedValues.propertyPrice, watchedValues.downPaymentPercent])

  const downPaymentAmount = useMemo(() => {
    return (
      (watchedValues.downPaymentPercent / 100) * watchedValues.propertyPrice
    )
  }, [watchedValues.propertyPrice, watchedValues.downPaymentPercent])

  // Calculate monthly insurance from annual percentage of loan amount
  const monthlyInsurance = useMemo(() => {
    return (watchedValues.insuranceRatePercent / 100 / 12) * loanAmount
  }, [watchedValues.insuranceRatePercent, loanAmount])

  // Calculate property value in DOP for IPI calculation (using exchange rate for USD properties)
  const propertyValueDOP = useMemo(() => {
    if (currency === 'DOP') {
      return watchedValues.propertyPrice
    }
    // Convert USD to DOP using sell rate (or fallback to 60)
    const rate = exchangeRate?.sell_rate || 60
    return watchedValues.propertyPrice * rate
  }, [watchedValues.propertyPrice, currency, exchangeRate])

  // Calculate taxable amount (only amount above RD$ 9.5M threshold)
  const taxableAmountDOP = useMemo(() => {
    return Math.max(0, propertyValueDOP - IPI_EXEMPTION_THRESHOLD_DOP)
  }, [propertyValueDOP])

  // Calculate annual IPI in DOP (3% of taxable amount only)
  const annualIPI_DOP = useMemo(() => {
    return (IPI_ANNUAL_RATE_PERCENT / 100) * taxableAmountDOP
  }, [taxableAmountDOP])

  // Calculate monthly IPI in DOP
  const monthlyIPI_DOP = useMemo(() => {
    return annualIPI_DOP / 12
  }, [annualIPI_DOP])

  // For display: convert back to property currency if needed
  const monthlyIPI = useMemo(() => {
    if (currency === 'DOP') {
      return monthlyIPI_DOP
    }
    // Convert DOP back to USD for display consistency
    const rate = exchangeRate?.sell_rate || 60
    return monthlyIPI_DOP / rate
  }, [monthlyIPI_DOP, currency, exchangeRate])

  const annualIPI = useMemo(() => {
    if (currency === 'DOP') {
      return annualIPI_DOP
    }
    const rate = exchangeRate?.sell_rate || 60
    return annualIPI_DOP / rate
  }, [annualIPI_DOP, currency, exchangeRate])

  // Calculate Transfer Tax (3% one-time payment at purchase)
  const transferTax = useMemo(() => {
    return (TRANSFER_TAX_RATE_PERCENT / 100) * watchedValues.propertyPrice
  }, [watchedValues.propertyPrice])

  const onCalculate = useCallback(
    (values: MortgageCalculatorValues) => {
      const principal =
        values.propertyPrice * (1 - values.downPaymentPercent / 100)

      // Calculate insurance
      const calculatedMonthlyInsurance =
        (values.insuranceRatePercent / 100 / 12) * principal

      const calculatedSummary = calculateLoanSummary(
        principal,
        values.interestRate,
        values.termYears,
        calculatedMonthlyInsurance,
        0 // IPI not included in monthly payment
      )
      const calculatedSchedule = calculateAmortizationSchedule(
        principal,
        values.interestRate,
        values.termYears,
        calculatedMonthlyInsurance,
        0 // IPI not included in monthly payment
      )

      setSummary(calculatedSummary)
      setSchedule(calculatedSchedule)
      setCalculated(true)
    },
    []
  )

  const formatNumberInput = (value: number | string) => {
    const num =
      typeof value === 'string' ? parseFloat(value.replace(/,/g, '')) : value
    if (isNaN(num)) return ''
    return new Intl.NumberFormat('es-DO').format(num)
  }

  return (
    <Card className="border-slate-200 dark:border-slate-800 overflow-hidden">
      <CardHeader className="bg-gradient-to-r from-primary/5 to-primary/10 border-b border-slate-100 dark:border-slate-800">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-primary/10 text-primary">
            <Calculator className="w-5 h-5" />
          </div>
          <div>
            <CardTitle className="text-lg font-bold">
              Calculadora de Hipoteca
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-0.5">
              Simula tu financiamiento para esta propiedad
            </p>
          </div>
        </div>
      </CardHeader>

      <CardContent className="p-6">
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onCalculate)} className="space-y-6">
            {/* Exchange Rate Card - Only shown for USD properties */}
            <ExchangeRateCard
              show={currency === 'USD'}
              onRateLoaded={setExchangeRate}
            />

            <div className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {/* Property Price */}
                <FormField
                  control={form.control}
                  name="propertyPrice"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Precio de la Propiedad
                      </FormLabel>
                      <FormControl>
                        <div className="relative mortgage-input-wrapper">
                          <div className="mortgage-icon-wrapper-muted">
                            <DollarSign className="w-4 h-4" />
                          </div>
                          <Input
                            {...field}
                            value={formatNumberInput(field.value)}
                            readOnly
                            className="pl-12 mortgage-input-readonly"
                            aria-label="Precio de la Propiedad"
                          />
                        </div>
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Down Payment */}
                <FormField
                  control={form.control}
                  name="downPaymentPercent"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Inicial (%)
                      </FormLabel>
                      <FormControl>
                        <div className="relative mortgage-input-wrapper">
                          <div className="mortgage-icon-wrapper-muted">
                            <Percent className="w-4 h-4" />
                          </div>
                          <Input
                            {...field}
                            type="number"
                            min={0}
                            max={100}
                            className="pl-12 mortgage-input"
                            onChange={e =>
                              field.onChange(parseFloat(e.target.value) || 0)
                            }
                            aria-label="Inicial"
                          />
                        </div>
                      </FormControl>
                      <p className="text-xs text-muted-foreground mt-1">
                        {formatCurrencyDOP(downPaymentAmount, currency)}
                      </p>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Loan Amount - Highlighted Result */}
                <div className="space-y-2">
                  <Label className="text-xs font-bold uppercase tracking-wider text-primary">
                    Monto del Préstamo
                  </Label>
                  <div className="relative">
                    <div className="mortgage-icon-wrapper">
                      <DollarSign className="w-4 h-4" />
                    </div>
                    <Input
                      value={formatNumberInput(loanAmount)}
                      readOnly
                      className="pl-12 mortgage-result-field"
                    />
                  </div>
                </div>

                {/* Interest Rate */}
                <FormField
                  control={form.control}
                  name="interestRate"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Tasa de Interés Anual (%)
                      </FormLabel>
                      <FormControl>
                        <div className="relative mortgage-input-wrapper">
                          <div className="mortgage-icon-wrapper-muted">
                            <TrendingUp className="w-4 h-4" />
                          </div>
                          <Input
                            {...field}
                            type="number"
                            step="0.1"
                            min={0}
                            max={50}
                            className="pl-12 mortgage-input"
                            onChange={e =>
                              field.onChange(parseFloat(e.target.value) || 0)
                            }
                          />
                        </div>
                      </FormControl>
                      <p className="text-xs text-muted-foreground mt-1 flex items-center gap-1">
                        <Info className="w-3 h-3" />
                        Tasa típica: 8.5% - 10%
                      </p>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Term Years */}
                <FormField
                  control={form.control}
                  name="termYears"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Plazo (Años)
                      </FormLabel>
                      <FormControl>
                        <div className="relative mortgage-input-wrapper">
                          <div className="mortgage-icon-wrapper-muted">
                            <Clock className="w-4 h-4" />
                          </div>
                          <Input
                            {...field}
                            type="number"
                            min={1}
                            max={30}
                            className="pl-12 mortgage-input"
                            onChange={e =>
                              field.onChange(parseInt(e.target.value) || 1)
                            }
                          />
                        </div>
                      </FormControl>
                      <p className="text-xs text-muted-foreground mt-1">
                        {field.value * 12} pagos mensuales
                      </p>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Insurance Rate Percent */}
                <FormField
                  control={form.control}
                  name="insuranceRatePercent"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Seguro Anual (%)
                      </FormLabel>
                      <FormControl>
                        <div className="relative mortgage-input-wrapper">
                          <div className="mortgage-icon-wrapper-muted">
                            <Percent className="w-4 h-4" />
                          </div>
                          <Input
                            {...field}
                            type="number"
                            min={0}
                            max={5}
                            step="0.1"
                            className="pl-12 mortgage-input"
                            onChange={e =>
                              field.onChange(parseFloat(e.target.value) || 0)
                            }
                          />
                        </div>
                      </FormControl>
                      <p className="text-xs text-muted-foreground mt-1">
                        Mensual: {formatCurrencyDOP(monthlyInsurance, currency)}
                      </p>
                      <p className="text-xs text-muted-foreground flex items-center gap-1">
                        <Info className="w-3 h-3" />
                        Típico: 1% - 2.5% anual
                      </p>
                      <FormMessage />
                    </FormItem>
                  )}
                />

              </div>

              {/* Tax Info Cards - Side by Side */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* IPI Annual Info Card (1% of property value above threshold) */}
                <div className="mortgage-transfer-card">
                  <div className="flex items-center gap-2 mb-2">
                    <div className="w-7 h-7 rounded-lg bg-blue-500/15 flex items-center justify-center">
                      <Info className="w-4 h-4 text-blue-500" />
                    </div>
                    <span className="text-xs font-bold uppercase text-blue-500 dark:text-blue-400">
                      IPI Anual (1%)
                    </span>
                  </div>
                  {taxableAmountDOP > 0 ? (
                    <>
                      <p className="text-xl font-bold text-slate-900 dark:text-white">
                        {formatCurrencyDOP(annualIPI, currency)}
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        Impuesto al Patrimonio Inmobiliario
                      </p>
                      {currency === 'USD' && (
                        <p className="text-xs text-muted-foreground">
                          Base gravable: {formatCurrencyDOP(taxableAmountDOP, 'DOP')}
                        </p>
                      )}
                    </>
                  ) : (
                    <>
                      <p className="text-xl font-bold text-primary">
                        Exento
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        Valor menor al umbral RD$ 9.5M
                      </p>
                    </>
                  )}
                </div>

                {/* Transfer Tax Info Card (3% one-time) */}
                <div className="mortgage-transfer-card">
                  <div className="flex items-center gap-2 mb-2">
                    <div className="w-7 h-7 rounded-lg bg-amber-500/15 flex items-center justify-center">
                      <Info className="w-4 h-4 text-amber-500" />
                    </div>
                    <span className="text-xs font-bold uppercase text-amber-500 dark:text-amber-400">
                      Impuesto de Transferencia (3%)
                    </span>
                  </div>
                  <p className="text-xl font-bold text-slate-900 dark:text-white">
                    {formatCurrencyDOP(transferTax, currency)}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    Pago único al momento de la compra
                  </p>
                </div>
              </div>

              {/* Calculate Button - Centered Outside Grid */}
              <div className="flex justify-center pt-2">
                <button
                  type="submit"
                  className="mortgage-btn-calculate flex items-center justify-center gap-2"
                >
                  <Calculator className="w-5 h-5" />
                  Calcular Ahora
                </button>
              </div>
            </div>

            {/* Results Section */}
            <AnimatePresence>
              {calculated && summary && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.3 }}
                >
                  <Separator className="my-6" />

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
                    <div className="p-4 rounded-2xl bg-gradient-to-br from-emerald-500 to-emerald-600 text-white shadow-lg shadow-emerald-500/20">
                      <p className="text-xs font-bold uppercase tracking-wider opacity-80 mb-1">
                        Cuota Mensual
                      </p>
                      <p className="text-2xl font-black tracking-tight">
                        {formatCurrencyDOP(summary.monthlyPITI, currency)}
                      </p>
                      <p className="text-xs opacity-70 mt-1">
                        P+I: {formatCurrencyDOP(summary.monthlyPI, currency)}
                      </p>
                    </div>

                    <div className="p-4 rounded-2xl bg-slate-100 dark:bg-slate-800">
                      <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1">
                        Total a Pagar
                      </p>
                      <p className="text-2xl font-black tracking-tight text-slate-900 dark:text-white">
                        {formatCurrencyDOP(summary.totalPaid, currency)}
                      </p>
                    </div>

                    <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/20 border border-rose-100 dark:border-rose-900/20">
                      <p className="text-xs font-bold uppercase tracking-wider text-rose-600 dark:text-rose-400 mb-1">
                        Total Intereses
                      </p>
                      <p className="text-2xl font-black tracking-tight text-rose-600 dark:text-rose-400">
                        {formatCurrencyDOP(summary.totalInterest, currency)}
                      </p>
                    </div>

                    <div className="p-4 rounded-2xl bg-blue-50 dark:bg-blue-950/20 border border-blue-100 dark:border-blue-900/20">
                      <p className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-blue-400 mb-1">
                        Total Seguro
                      </p>
                      <p className="text-2xl font-black tracking-tight text-blue-600 dark:text-blue-400">
                        {formatCurrencyDOP(summary.totalInsurance, currency)}
                      </p>
                    </div>
                  </div>

                  <AmortizationDialog
                    schedule={schedule}
                    currency={currency}
                    monthlyPI={summary.monthlyPI}
                    monthlyPITI={summary.monthlyPITI}
                    totalInterest={summary.totalInterest}
                    totalInsurance={summary.totalInsurance}
                  />
                </motion.div>
              )}
            </AnimatePresence>
          </form>
        </Form>
      </CardContent>
    </Card>
  )
}
