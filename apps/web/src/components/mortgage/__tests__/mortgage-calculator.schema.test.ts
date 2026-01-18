import { mortgageCalculatorSchema } from '../mortgage-calculator.schema'

describe('mortgageCalculatorSchema', () => {
  it('should validate correct input with insurance rate', () => {
    const validInput = {
      propertyPrice: 5000000,
      downPaymentPercent: 20,
      interestRate: 9.5,
      termYears: 25,
      insuranceRatePercent: 1.5,
      currency: 'DOP' as const,
    }

    const result = mortgageCalculatorSchema.safeParse(validInput)
    expect(result.success).toBe(true)
  })

  it('should reject negative property price', () => {
    const input = {
      propertyPrice: -100,
      downPaymentPercent: 20,
      interestRate: 9.5,
      termYears: 25,
      insuranceRatePercent: 1.5,
      currency: 'DOP' as const,
    }

    const result = mortgageCalculatorSchema.safeParse(input)
    expect(result.success).toBe(false)
  })

  it('should reject down payment over 100%', () => {
    const input = {
      propertyPrice: 5000000,
      downPaymentPercent: 150,
      interestRate: 9.5,
      termYears: 25,
      insuranceRatePercent: 1.5,
      currency: 'DOP' as const,
    }

    const result = mortgageCalculatorSchema.safeParse(input)
    expect(result.success).toBe(false)
  })

  it('should reject term over 30 years', () => {
    const input = {
      propertyPrice: 5000000,
      downPaymentPercent: 20,
      interestRate: 9.5,
      termYears: 40,
      insuranceRatePercent: 1.5,
      currency: 'DOP' as const,
    }

    const result = mortgageCalculatorSchema.safeParse(input)
    expect(result.success).toBe(false)
  })

  it('should reject negative insurance rate', () => {
    const input = {
      propertyPrice: 5000000,
      downPaymentPercent: 20,
      interestRate: 9.5,
      termYears: 25,
      insuranceRatePercent: -0.5,
      currency: 'DOP' as const,
    }

    const result = mortgageCalculatorSchema.safeParse(input)
    expect(result.success).toBe(false)
  })

  it('should reject insurance rate over 5%', () => {
    const input = {
      propertyPrice: 5000000,
      downPaymentPercent: 20,
      interestRate: 9.5,
      termYears: 25,
      insuranceRatePercent: 6,
      currency: 'DOP' as const,
    }

    const result = mortgageCalculatorSchema.safeParse(input)
    expect(result.success).toBe(false)
  })
})
