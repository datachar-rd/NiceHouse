export interface AmortizationEntry {
  month: number
  date: Date
  openingBalance: number
  payment: number // P+I only
  interest: number
  principal: number
  closingBalance: number
  insurance: number // Monthly insurance
  tax: number // Monthly property tax
  totalPayment: number // PITI total
}

export interface LoanSummary {
  monthlyPI: number
  monthlyPITI: number
  monthlyInsurance: number
  monthlyTax: number
  totalPaid: number
  totalInterest: number
  totalInsurance: number
  totalTax: number
  totalPayments: number
}

/**
 * Calculate monthly mortgage payment using PMT formula
 * PMT = P * [r(1+r)^n] / [(1+r)^n - 1]
 * @param principal - Loan amount
 * @param annualRate - Annual interest rate (percentage, e.g., 8 for 8%)
 * @param years - Loan term in years
 * @returns Monthly payment amount
 */
export function calculateMonthlyPayment(
  principal: number,
  annualRate: number,
  years: number
): number {
  if (principal <= 0) return 0
  if (years <= 0) return 0

  const monthlyRate = annualRate / 100 / 12
  const totalPayments = years * 12

  if (monthlyRate === 0) {
    return principal / totalPayments
  }

  const factor = Math.pow(1 + monthlyRate, totalPayments)
  return principal * (monthlyRate * factor) / (factor - 1)
}

/**
 * Generate full amortization schedule with PITI breakdown
 * @param principal - Loan amount
 * @param annualRate - Annual interest rate (percentage)
 * @param years - Loan term in years
 * @param monthlyInsurance - Monthly home insurance cost
 * @param monthlyTax - Monthly property tax cost
 * @param startDate - Optional start date for the loan
 * @returns Array of monthly amortization entries with PITI
 */
export function calculateAmortizationSchedule(
  principal: number,
  annualRate: number,
  years: number,
  monthlyInsurance: number = 0,
  monthlyTax: number = 0,
  startDate: Date = new Date()
): AmortizationEntry[] {
  const schedule: AmortizationEntry[] = []
  const monthlyPayment = calculateMonthlyPayment(principal, annualRate, years)
  const monthlyRate = annualRate / 100 / 12
  const totalPayments = years * 12

  let balance = principal

  for (let month = 1; month <= totalPayments; month++) {
    const date = new Date(startDate)
    date.setMonth(date.getMonth() + month)

    const interest = balance * monthlyRate
    const principalPaid = monthlyPayment - interest
    const closingBalance = Math.max(0, balance - principalPaid)
    const totalPITI = monthlyPayment + monthlyInsurance + monthlyTax

    schedule.push({
      month,
      date,
      openingBalance: balance,
      payment: monthlyPayment,
      interest,
      principal: principalPaid,
      closingBalance,
      insurance: monthlyInsurance,
      tax: monthlyTax,
      totalPayment: totalPITI,
    })

    balance = closingBalance
  }

  return schedule
}

/**
 * Format number as Dominican Peso or USD
 */
export function formatCurrencyDOP(
  value: number,
  currency: 'DOP' | 'USD' = 'DOP'
): string {
  return new Intl.NumberFormat('es-DO', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value)
}

/**
 * Calculate loan summary statistics with PITI
 */
export function calculateLoanSummary(
  principal: number,
  annualRate: number,
  years: number,
  monthlyInsurance: number = 0,
  monthlyTax: number = 0
): LoanSummary {
  const monthlyPI = calculateMonthlyPayment(principal, annualRate, years)
  const monthlyPITI = monthlyPI + monthlyInsurance + monthlyTax
  const totalPayments = years * 12
  const totalPaid = monthlyPITI * totalPayments
  const totalInterest = (monthlyPI * totalPayments) - principal
  const totalInsurance = monthlyInsurance * totalPayments
  const totalTax = monthlyTax * totalPayments

  return {
    monthlyPI, // Principal + Interest only
    monthlyPITI, // Full PITI payment
    monthlyInsurance,
    monthlyTax,
    totalPaid,
    totalInterest,
    totalInsurance,
    totalTax,
    totalPayments,
  }
}
