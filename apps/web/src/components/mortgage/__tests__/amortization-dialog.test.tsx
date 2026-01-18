import { render, screen, fireEvent } from '@testing-library/react'
import { AmortizationDialog } from '../amortization-dialog'

const mockSchedule = [
  {
    month: 1,
    date: new Date('2024-02-01'),
    openingBalance: 100000,
    payment: 1000,
    interest: 667,
    principal: 333,
    closingBalance: 99667,
    insurance: 200,
    totalPayment: 1200,
  },
  {
    month: 2,
    date: new Date('2024-03-01'),
    openingBalance: 99667,
    payment: 1000,
    interest: 664,
    principal: 336,
    closingBalance: 99331,
    insurance: 200,
    totalPayment: 1200,
  },
]

describe('AmortizationDialog', () => {
  const defaultProps = {
    schedule: mockSchedule,
    currency: 'DOP' as const,
    monthlyPI: 1000,
    monthlyPITI: 1200,
    totalInterest: 5000,
    totalInsurance: 24000,
  }

  it('should render trigger button', () => {
    render(<AmortizationDialog {...defaultProps} />)
    expect(screen.getByText(/Tabla de Amortización/i)).toBeInTheDocument()
  })

  it('should open dialog when button clicked', () => {
    render(<AmortizationDialog {...defaultProps} />)
    fireEvent.click(screen.getByText(/Tabla de Amortización/i))
    expect(screen.getByRole('dialog')).toBeInTheDocument()
  })

  it('should display amortization table headers including insurance', () => {
    render(<AmortizationDialog {...defaultProps} />)
    fireEvent.click(screen.getByText(/Tabla de Amortización/i))

    // Check for table headers using getAllByText since some text appears in both summary and table
    expect(screen.getByText('Fecha')).toBeInTheDocument()
    expect(screen.getByText('Balance')).toBeInTheDocument()
    expect(screen.getByText('Capital')).toBeInTheDocument()
    expect(screen.getByText('Total')).toBeInTheDocument()
    // These appear in both summary and table header, so we use getAllByText
    expect(screen.getAllByText(/Interés/i).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText(/Seguro/i).length).toBeGreaterThanOrEqual(1)
  })

  it('should display summary stats in header', () => {
    render(<AmortizationDialog {...defaultProps} />)
    fireEvent.click(screen.getByText(/Tabla de Amortización/i))

    expect(screen.getByText(/Cuota Mensual/i)).toBeInTheDocument()
    expect(screen.getByText(/Total Intereses/i)).toBeInTheDocument()
    expect(screen.getByText(/Total Seguro/i)).toBeInTheDocument()
  })

  it('should display schedule entries', () => {
    render(<AmortizationDialog {...defaultProps} />)
    fireEvent.click(screen.getByText(/Tabla de Amortización/i))

    expect(screen.getByText('1')).toBeInTheDocument()
    expect(screen.getByText('2')).toBeInTheDocument()
  })
})
