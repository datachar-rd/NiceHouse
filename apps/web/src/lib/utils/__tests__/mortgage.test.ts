import {
  calculateMonthlyPayment,
  calculateAmortizationSchedule,
  calculateLoanSummary,
  formatCurrencyDOP,
  type AmortizationEntry,
  type LoanSummary,
} from '../mortgage'

describe('Mortgage Calculations', () => {
  describe('calculateMonthlyPayment', () => {
    it('should calculate correct monthly payment for standard loan', () => {
      // Loan: $100,000, 8% annual rate, 30 years
      const result = calculateMonthlyPayment(100000, 8, 30)
      // Expected PMT = $733.76 (rounded)
      expect(result).toBeCloseTo(733.76, 0)
    })

    it('should handle zero interest rate', () => {
      const result = calculateMonthlyPayment(120000, 0, 10)
      // 120000 / (10 * 12) = 1000
      expect(result).toBe(1000)
    })

    it('should return 0 for zero principal', () => {
      const result = calculateMonthlyPayment(0, 8, 30)
      expect(result).toBe(0)
    })

    it('should return 0 for zero years', () => {
      const result = calculateMonthlyPayment(100000, 8, 0)
      expect(result).toBe(0)
    })
  })

  describe('calculateAmortizationSchedule', () => {
    it('should generate correct number of entries', () => {
      const schedule = calculateAmortizationSchedule(100000, 8, 5)
      expect(schedule).toHaveLength(60) // 5 years * 12 months
    })

    it('should have zero closing balance at end', () => {
      const schedule = calculateAmortizationSchedule(100000, 8, 5)
      const lastEntry = schedule[schedule.length - 1]
      expect(lastEntry.closingBalance).toBeCloseTo(0, 2)
    })

    it('should have correct first entry structure with PITI', () => {
      const schedule = calculateAmortizationSchedule(100000, 8, 30, 200, 150)
      const first = schedule[0]

      expect(first).toHaveProperty('month')
      expect(first).toHaveProperty('openingBalance')
      expect(first).toHaveProperty('payment')
      expect(first).toHaveProperty('interest')
      expect(first).toHaveProperty('principal')
      expect(first).toHaveProperty('closingBalance')
      expect(first).toHaveProperty('insurance')
      expect(first).toHaveProperty('tax')
      expect(first).toHaveProperty('totalPayment')
      expect(first.openingBalance).toBe(100000)
      expect(first.insurance).toBe(200)
      expect(first.tax).toBe(150)
    })

    it('should calculate correct total PITI payment', () => {
      const schedule = calculateAmortizationSchedule(100000, 8, 30, 200, 150)
      const first = schedule[0]
      // totalPayment = P+I payment + insurance + tax
      expect(first.totalPayment).toBeCloseTo(first.payment + 200 + 150, 2)
    })
  })

  describe('formatCurrencyDOP', () => {
    it('should format DOP currency correctly', () => {
      const result = formatCurrencyDOP(1500000)
      expect(result).toMatch(/RD\$/)
      expect(result).toMatch(/1.*500.*000/)
    })

    it('should format USD currency correctly', () => {
      const result = formatCurrencyDOP(25000, 'USD')
      expect(result).toMatch(/\$/)
      expect(result).toMatch(/25.*000/)
    })
  })

  describe('calculateLoanSummary', () => {
    it('should calculate correct loan summary with PITI', () => {
      const summary = calculateLoanSummary(100000, 8, 30, 200, 150)
      expect(summary.monthlyPI).toBeCloseTo(733.76, 0)
      expect(summary.monthlyPITI).toBeCloseTo(1083.76, 0) // 733.76 + 200 + 150
      expect(summary.totalPayments).toBe(360) // 30 years * 12
    })

    it('should calculate correct totals', () => {
      const summary = calculateLoanSummary(100000, 8, 5, 100, 50)
      expect(summary.totalInsurance).toBe(6000) // 100 * 60
      expect(summary.totalTax).toBe(3000) // 50 * 60
    })

    it('should handle zero insurance and tax', () => {
      const summary = calculateLoanSummary(100000, 8, 30)
      expect(summary.monthlyInsurance).toBe(0)
      expect(summary.monthlyTax).toBe(0)
      expect(summary.monthlyPI).toBe(summary.monthlyPITI)
    })

    it('should calculate correct total interest', () => {
      const summary = calculateLoanSummary(100000, 8, 30)
      // Total paid = monthly * 360, Total interest = Total paid - principal
      const expectedTotalPaid = summary.monthlyPI * 360
      expect(summary.totalInterest).toBeCloseTo(expectedTotalPaid - 100000, 0)
    })
  })
})
