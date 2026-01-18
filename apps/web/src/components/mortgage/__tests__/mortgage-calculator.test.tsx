import { describe, it, expect } from '@jest/globals'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MortgageCalculator } from '../mortgage-calculator'

describe('MortgageCalculator', () => {
  const defaultProps = {
    propertyPrice: 5000000,
    currency: 'DOP' as const,
  }

  it('should render with property price pre-filled', () => {
    render(<MortgageCalculator {...defaultProps} />)
    expect(screen.getByText(/Calculadora de Hipoteca/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Precio de la Propiedad/i)).toHaveValue('5,000,000')
  })

  it('should show calculated monthly payment', async () => {
    render(<MortgageCalculator {...defaultProps} />)
    const calculateBtn = screen.getByRole('button', { name: /Calcular/i })
    fireEvent.click(calculateBtn)

    await waitFor(() => {
      expect(screen.getByText(/Cuota Mensual/i)).toBeInTheDocument()
    })
  })

  it('should update loan amount when down payment changes', async () => {
    const user = userEvent.setup()
    render(<MortgageCalculator {...defaultProps} />)

    const downPaymentInput = screen.getByLabelText(/Inicial/i)
    await user.clear(downPaymentInput)
    await user.type(downPaymentInput, '30')

    // With 30% down on 5,000,000, loan should be 3,500,000
    await waitFor(() => {
      const loanAmountInput = screen.getByDisplayValue('3,500,000')
      expect(loanAmountInput).toBeInTheDocument()
    })
  })

  it('should show amortization button after calculation', async () => {
    render(<MortgageCalculator {...defaultProps} />)
    fireEvent.click(screen.getByRole('button', { name: /Calcular/i }))

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Tabla de Amortización/i })).toBeInTheDocument()
    })
  })

  it('should display property price in USD currency', () => {
    render(<MortgageCalculator propertyPrice={100000} currency="USD" />)
    expect(screen.getByLabelText(/Precio de la Propiedad/i)).toHaveValue('100,000')
  })

  it('should have default interest rate for Dominican market', () => {
    render(<MortgageCalculator {...defaultProps} />)
    // Find the interest rate input by its number input type and the label association
    const interestInputs = screen.getAllByRole('spinbutton')
    // Interest rate is the one with value 9.5 (default)
    const interestInput = interestInputs.find(input =>
      (input as HTMLInputElement).value === '9.5'
    )
    expect(interestInput).toBeInTheDocument()
  })

  it('should calculate with default 20% down payment', () => {
    render(<MortgageCalculator {...defaultProps} />)
    // With 5,000,000 property and 20% down, loan should be 4,000,000
    // The loan amount input has this value formatted
    const loanAmountInput = screen.getByDisplayValue('4,000,000')
    expect(loanAmountInput).toBeInTheDocument()
  })

  it('should display total interest after calculation', async () => {
    render(<MortgageCalculator {...defaultProps} />)
    fireEvent.click(screen.getByRole('button', { name: /Calcular/i }))

    await waitFor(() => {
      expect(screen.getByText(/Total Intereses/i)).toBeInTheDocument()
    })
  })

  it('should show 240 monthly payments for 20 year term', () => {
    render(<MortgageCalculator {...defaultProps} />)
    // Default term is 20 years = 240 monthly payments
    expect(screen.getByText(/240 pagos mensuales/i)).toBeInTheDocument()
  })

  it('should render form fields for insurance rate and auto-calculated IPI', () => {
    render(<MortgageCalculator {...defaultProps} />)
    expect(screen.getByText(/Seguro Anual/i)).toBeInTheDocument()
    expect(screen.getByText(/IPI Mensual \(3% anual\)/i)).toBeInTheDocument()
  })

  it('should show Dominican market info text', () => {
    render(<MortgageCalculator {...defaultProps} />)
    expect(screen.getByText(/Tasa típica: 8.5% - 10%/i)).toBeInTheDocument()
  })
})
