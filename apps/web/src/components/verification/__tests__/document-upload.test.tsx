import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { DocumentUpload } from '../document-upload'

// Mock fetch
global.fetch = jest.fn()
const mockFetch = fetch as jest.MockedFunction<typeof fetch>

// Mock URL.createObjectURL
global.URL.createObjectURL = jest.fn(() => 'mock-url')
global.URL.revokeObjectURL = jest.fn()

describe('DocumentUpload', () => {
  const defaultProps = {
    verificationId: 'verification-123',
    onDocumentUploaded: jest.fn(),
    onNext: jest.fn(),
    onBack: jest.fn(),
    canProceed: false
  }

  beforeEach(() => {
    mockFetch.mockClear()
    defaultProps.onDocumentUploaded.mockClear()
    defaultProps.onNext.mockClear()
    defaultProps.onBack.mockClear()
  })

  it('renders document upload interface', () => {
    render(<DocumentUpload {...defaultProps} />)
    
    expect(screen.getByText('Subir Cédula Dominicana')).toBeInTheDocument()
    expect(screen.getByText('Frente de la Cédula')).toBeInTheDocument()
    expect(screen.getByText('Reverso de la Cédula')).toBeInTheDocument()
    expect(screen.getByText('Consejos para mejores fotos')).toBeInTheDocument()
  })

  it('shows quality guidance tips', () => {
    render(<DocumentUpload {...defaultProps} />)
    
    expect(screen.getByText('• Asegúrate de que toda la cédula sea visible')).toBeInTheDocument()
    expect(screen.getByText('• Usa buena iluminación, evita sombras')).toBeInTheDocument()
    expect(screen.getByText('• Mantén la cédula plana, sin dobleces')).toBeInTheDocument()
  })

  it('handles file selection for front document', async () => {
    render(<DocumentUpload {...defaultProps} />)
    
    const file = new File(['test'], 'cedula-front.jpg', { type: 'image/jpeg' })
    const input = screen.getAllByRole('button', { name: /seleccionar archivo/i })[0]
    
    // Find the hidden file input
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    await waitFor(() => {
      expect(URL.createObjectURL).toHaveBeenCalledWith(file)
    })
  })

  it('validates file type', () => {
    const alertSpy = jest.spyOn(window, 'alert').mockImplementation()
    render(<DocumentUpload {...defaultProps} />)
    
    const file = new File(['test'], 'document.pdf', { type: 'application/pdf' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    expect(alertSpy).toHaveBeenCalledWith('Por favor selecciona una imagen válida')
    alertSpy.mockRestore()
  })

  it('validates file size', () => {
    const alertSpy = jest.spyOn(window, 'alert').mockImplementation()
    render(<DocumentUpload {...defaultProps} />)
    
    // Create a file larger than 10MB
    const largeFile = new File(['x'.repeat(11 * 1024 * 1024)], 'large.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [largeFile],
      writable: false,
    })

    fireEvent.change(fileInput)

    expect(alertSpy).toHaveBeenCalledWith('El archivo es demasiado grande. Máximo 10MB.')
    alertSpy.mockRestore()
  })

  it('uploads document successfully', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ document_id: 'doc-123' })
    } as Response)

    render(<DocumentUpload {...defaultProps} />)
    
    // Simulate file selection
    const file = new File(['test'], 'cedula-front.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    // Wait for file to be processed and upload button to appear
    await waitFor(() => {
      const uploadButton = screen.getByText('Subir')
      expect(uploadButton).toBeInTheDocument()
    })

    const uploadButton = screen.getByText('Subir')
    fireEvent.click(uploadButton)

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        '/api/verification/verification-123/upload-document',
        expect.objectContaining({
          method: 'POST',
          body: expect.any(FormData)
        })
      )
    })

    await waitFor(() => {
      expect(defaultProps.onDocumentUploaded).toHaveBeenCalledWith('cedula_front', true)
    })
  })

  it('handles upload error', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Upload failed'))

    render(<DocumentUpload {...defaultProps} />)
    
    // Simulate file selection and upload
    const file = new File(['test'], 'cedula-front.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    await waitFor(() => {
      const uploadButton = screen.getByText('Subir')
      fireEvent.click(uploadButton)
    })

    await waitFor(() => {
      expect(screen.getByText('Upload failed')).toBeInTheDocument()
      expect(defaultProps.onDocumentUploaded).toHaveBeenCalledWith('cedula_front', false)
    })
  })

  it('removes document when close button is clicked', async () => {
    render(<DocumentUpload {...defaultProps} />)
    
    // Simulate file selection
    const file = new File(['test'], 'cedula-front.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    await waitFor(() => {
      const closeButton = document.querySelector('button[aria-label="Remove document"]') || 
                         screen.getByRole('button', { name: /close/i })
      expect(closeButton).toBeInTheDocument()
    })

    const closeButton = document.querySelector('button') as HTMLButtonElement
    fireEvent.click(closeButton)

    expect(URL.revokeObjectURL).toHaveBeenCalled()
    expect(defaultProps.onDocumentUploaded).toHaveBeenCalledWith('cedula_front', false)
  })

  it('enables continue button when both documents uploaded', () => {
    render(<DocumentUpload {...defaultProps} canProceed={true} />)
    
    const continueButton = screen.getByText('Continuar')
    expect(continueButton).not.toBeDisabled()
  })

  it('disables continue button when documents not uploaded', () => {
    render(<DocumentUpload {...defaultProps} canProceed={false} />)
    
    const continueButton = screen.getByText('Continuar')
    expect(continueButton).toBeDisabled()
  })

  it('calls onBack when back button is clicked', () => {
    render(<DocumentUpload {...defaultProps} />)
    
    const backButton = screen.getByText('Atrás')
    fireEvent.click(backButton)
    
    expect(defaultProps.onBack).toHaveBeenCalled()
  })

  it('calls onNext when continue button is clicked', () => {
    render(<DocumentUpload {...defaultProps} canProceed={true} />)
    
    const continueButton = screen.getByText('Continuar')
    fireEvent.click(continueButton)
    
    expect(defaultProps.onNext).toHaveBeenCalled()
  })
})