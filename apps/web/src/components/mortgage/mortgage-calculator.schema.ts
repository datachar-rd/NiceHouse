import { z } from 'zod'

export const mortgageCalculatorSchema = z.object({
  propertyPrice: z
    .number()
    .min(1, 'Property price must be greater than 0'),
  downPaymentPercent: z
    .number()
    .min(0, 'Down payment cannot be negative')
    .max(100, 'Down payment cannot exceed 100%'),
  interestRate: z
    .number()
    .min(0, 'Interest rate cannot be negative')
    .max(50, 'Interest rate seems too high'),
  termYears: z
    .number()
    .min(1, 'Minimum term is 1 year')
    .max(30, 'Maximum term is 30 years'),
  insuranceRatePercent: z
    .number()
    .min(0, 'Insurance rate cannot be negative')
    .max(5, 'Insurance rate cannot exceed 5%'),
  currency: z.enum(['DOP', 'USD']),
})

export type MortgageCalculatorValues = z.infer<typeof mortgageCalculatorSchema>

// Default values for Dominican market
export const defaultMortgageValues: MortgageCalculatorValues = {
  propertyPrice: 0,
  downPaymentPercent: 20, // Common in DR
  interestRate: 9.5, // Typical bank rate in DR
  termYears: 20,
  insuranceRatePercent: 1.5, // Typical 1-2.5% annual (combined homeowner + mortgage protection)
  currency: 'DOP',
}

// IPI (Impuesto al Patrimonio Inmobiliario) configuration
// Note: IPI only applies to property value ABOVE the exemption threshold
// Source: DGII - https://dgii.gov.do/impuestos/patrimonio-inmobiliario
export const IPI_ANNUAL_RATE_PERCENT = 1 // 1% annual of taxable amount (not 3%!)
export const IPI_EXEMPTION_THRESHOLD_DOP = 10_190_833 // RD$ 10,190,833 exempt (2024)

// Transfer Tax (Impuesto de Transferencia Inmobiliaria) - One-time payment
// This is the 3% tax paid when purchasing a property
export const TRANSFER_TAX_RATE_PERCENT = 3 // 3% one-time payment at purchase

// Common interest rates from Dominican banks (reference)
export const commonInterestRates = [
  { bank: 'Banreservas', rate: 8.95 },
  { bank: 'Popular', rate: 9.25 },
  { bank: 'BHD León', rate: 9.5 },
  { bank: 'Scotiabank', rate: 9.75 },
] as const
