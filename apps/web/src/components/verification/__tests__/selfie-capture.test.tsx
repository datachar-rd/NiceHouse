import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { SelfieCapture } from '../selfie-capture'

// Mock fetch
global.fetch = jest.fn()
const mockFetch = fetch as jest.MockedFunction<typeof fetch>

// Mock URL.createObjectURL
global.URL.createObjectURL = jest.fn(() => 'mock-url')
global.URL.revokeObjectURL = jest.fn()

// Mock navigator.mediaDevices
const mockGetUserMedia = jest.fn()
Object.defineProperty(navigator, 'mediaDevices', {
  value: {
    getUserMedia: mockGetUserMedia
  },
  writable: true
})

// Mock HTMLVideoElement
Object.defineProperty(HTMLVideoElement.prototype, 'videoWidth', {
  value: 640,
  writable: true
})

Object.defineProperty(HTMLVideoElement.prototype, 'videoHeight', {
  value: 480,
  writable: true
})

// Mock HTMLCanvasElement
const mockToBlob = jest.fn()
Object.defineProperty(HTMLCanvasElement.prototype, 'toBlob', {
  value: mockToBlob,
  writable: true
})

const mockGetContext = jest.fn(() => ({
  drawImage: jest.fn()
}))
Object.defineProperty(HTMLCanvasElement.prototype, 'getContext', {
  value: mockGetContext,
  writable: true
})

describe('SelfieCapture', () => {
  const defaultProps = {
    verificationId: 'verification-123',
    onSelfieUploaded: jest.fn(),
    onNext: jest.fn(),
    onBack: jest.fn(),
    canProceed: false
  }

  beforeEach(() => {
    mockFetch.mockClear()
    mockGetUserMedia.mockClear()
    mockToBlob.mockClear()
    defaultProps.onSelfieUploaded.mockClear()
    defaultProps.onNext.mockClear()
    defaultProps.onBack.mockClear()
  })

  it('renders selfie capture interface', () => {
    render(<SelfieCapture {...defaultProps} />)
    
    expect(screen.getByText('Selfie de Verificación')).toBeInTheDocument()
    expect(screen.getByText('Consejos para una buena selfie')).toBeInTheDocument()
    expect(screen.getByText('• Mira directamente a la cámara')).toBeInTheDocument()
  })

  it('shows liveness guidance tips', () => {
    render(<SelfieCapture {...defaultProps} />)
    
    expect(screen.getByText('• Mira directamente a la cámara')).toBeInTheDocument()
    expect(screen.getByText('• Asegúrate de tener buena iluminación')).toBeInTheDocument()
    expect(screen.getByText('• Mantén una expresión neutral')).toBeInTheDocument()
    expect(screen.getByText('• No uses lentes oscuros o sombreros')).toBeInTheDocument()
  })

  it('starts camera when use camera button is clicked', async () => {
    const mockStream = {
      getTracks: jest.fn(() => [{ stop: jest.fn() }])
    }
    mockGetUserMedia.mockResolvedValueOnce(mockStream)

    render(<SelfieCapture {...defaultProps} />)
    
    const cameraButton = screen.getByText('Usar Cámara')
    fireEvent.click(cameraButton)

    await waitFor(() => {
      expect(mockGetUserMedia).toHaveBeenCalledWith({
        video: {
          width: { ideal: 640 },
          height: { ideal: 480 },
          facingMode: 'user'
        }
      })
    })
  })

  it('handles camera permission error', async () => {
    mockGetUserMedia.mockRejectedValueOnce(new Error('Permission denied'))

    render(<SelfieCapture {...defaultProps} />)
    
    const cameraButton = screen.getByText('Usar Cámara')
    fireEvent.click(cameraButton)

    await waitFor(() => {
      expect(screen.getByText(/No se pudo acceder a la cámara/)).toBeInTheDocument()
    })
  })

  it('captures photo when capture button is clicked', async () => {
    const mockStream = {
      getTracks: jest.fn(() => [{ stop: jest.fn() }])
    }
    mockGetUserMedia.mockResolvedValueOnce(mockStream)
    
    const mockBlob = new Blob(['test'], { type: 'image/jpeg' })
    mockToBlob.mockImplementation((callback) => callback(mockBlob))

    render(<SelfieCapture {...defaultProps} />)
    
    // Start camera first
    const cameraButton = screen.getByText('Usar Cámara')
    fireEvent.click(cameraButton)

    await waitFor(() => {
      const captureButton = screen.getByText('Capturar')
      expect(captureButton).toBeInTheDocument()
    })

    const captureButton = screen.getByText('Capturar')
    fireEvent.click(captureButton)

    await waitFor(() => {
      expect(mockToBlob).toHaveBeenCalled()
      expect(URL.createObjectURL).toHaveBeenCalledWith(mockBlob)
    })
  })

  it('handles file selection from gallery', async () => {
    render(<SelfieCapture {...defaultProps} />)
    
    const file = new File(['test'], 'selfie.jpg', { type: 'image/jpeg' })
    const uploadButton = screen.getByText('Subir Archivo')
    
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

  it('validates file type for gallery selection', () => {
    const alertSpy = jest.spyOn(window, 'alert').mockImplementation()
    render(<SelfieCapture {...defaultProps} />)
    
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

  it('uploads selfie successfully', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ liveness_score: 0.95 })
    } as Response)

    render(<SelfieCapture {...defaultProps} />)
    
    // Simulate file selection
    const file = new File(['test'], 'selfie.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    // Wait for upload button to appear
    await waitFor(() => {
      const uploadButton = screen.getByText('Subir Selfie')
      expect(uploadButton).toBeInTheDocument()
    })

    const uploadButton = screen.getByText('Subir Selfie')
    fireEvent.click(uploadButton)

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        '/api/verification/verification-123/upload-selfie',
        expect.objectContaining({
          method: 'POST',
          body: expect.any(FormData)
        })
      )
    })

    await waitFor(() => {
      expect(defaultProps.onSelfieUploaded).toHaveBeenCalledWith(true)
      expect(screen.getByText('Subido correctamente')).toBeInTheDocument()
      expect(screen.getByText('Puntuación de vida: 95.0%')).toBeInTheDocument()
    })
  })

  it('handles upload error', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Upload failed'))

    render(<SelfieCapture {...defaultProps} />)
    
    // Simulate file selection
    const file = new File(['test'], 'selfie.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    await waitFor(() => {
      const uploadButton = screen.getByText('Subir Selfie')
      fireEvent.click(uploadButton)
    })

    await waitFor(() => {
      expect(screen.getByText('Upload failed')).toBeInTheDocument()
      expect(defaultProps.onSelfieUploaded).toHaveBeenCalledWith(false)
    })
  })

  it('retakes selfie when retake button is clicked', async () => {
    render(<SelfieCapture {...defaultProps} />)
    
    // Simulate file selection first
    const file = new File(['test'], 'selfie.jpg', { type: 'image/jpeg' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false,
    })

    fireEvent.change(fileInput)

    await waitFor(() => {
      const retakeButton = screen.getByText('Tomar Otra')
      expect(retakeButton).toBeInTheDocument()
    })

    const retakeButton = screen.getByText('Tomar Otra')
    fireEvent.click(retakeButton)

    expect(URL.revokeObjectURL).toHaveBeenCalled()
    expect(defaultProps.onSelfieUploaded).toHaveBeenCalledWith(false)
  })

  it('calls onBack when back button is clicked', () => {
    render(<SelfieCapture {...defaultProps} />)
    
    const backButton = screen.getByText('Atrás')
    fireEvent.click(backButton)
    
    expect(defaultProps.onBack).toHaveBeenCalled()
  })

  it('calls onNext when continue button is clicked and can proceed', () => {
    render(<SelfieCapture {...defaultProps} canProceed={true} />)
    
    const continueButton = screen.getByText('Continuar')
    fireEvent.click(continueButton)
    
    expect(defaultProps.onNext).toHaveBeenCalled()
  })

  it('disables continue button when cannot proceed', () => {
    render(<SelfieCapture {...defaultProps} canProceed={false} />)
    
    const continueButton = screen.getByText('Continuar')
    expect(continueButton).toBeDisabled()
  })
})