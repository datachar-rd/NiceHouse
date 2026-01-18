import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { FileUpload } from '../file-upload'
import { useAuth } from '@/providers/auth-provider'
import { useToast } from '@/components/ui/use-toast'

// Mock the hooks
jest.mock('@/providers/auth-provider')
jest.mock('@/components/ui/use-toast')

const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>
const mockUseToast = useToast as jest.MockedFunction<typeof useToast>

// Mock XMLHttpRequest
const mockXHR = {
  open: jest.fn(),
  send: jest.fn(),
  setRequestHeader: jest.fn(),
  upload: {
    addEventListener: jest.fn()
  },
  addEventListener: jest.fn(),
  status: 201,
  responseText: JSON.stringify({
    message: {
      id: 'msg-1',
      conversation_id: 'conv-1',
      sender_id: 'user-1',
      message_type: 'image',
      content: 'test-image.jpg',
      metadata: {
        file_info: {
          file_url: 'https://example.com/test-image.jpg',
          original_filename: 'test-image.jpg',
          file_size: 1024
        }
      },
      created_at: '2024-01-01T12:00:00Z',
      is_read: false
    }
  })
}

// Mock XMLHttpRequest constructor
;(global as any).XMLHttpRequest = jest.fn(() => mockXHR)

describe('FileUpload', () => {
  const mockAuthReturn = {
    user: {
      id: 'test-user-id',
      email: 'test@example.com',
      first_name: 'Test',
      last_name: 'User',
      emailVerified: true
    },
    isLoading: false,
    isAuthenticated: true,
    signOut: jest.fn(),
    refreshUser: jest.fn(),
    getValidToken: jest.fn().mockResolvedValue('test-token')
  }

  const mockToast = jest.fn()
  const mockOnFileUploaded = jest.fn()
  const mockOnUploadStart = jest.fn()
  const mockOnUploadEnd = jest.fn()

  beforeEach(() => {
    mockUseAuth.mockReturnValue(mockAuthReturn)
    mockUseToast.mockReturnValue({ toast: mockToast })
    
    // Reset XHR mock
    jest.clearAllMocks()
  })

  it('renders upload button correctly', () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    expect(screen.getByRole('button')).toBeInTheDocument()
  })

  it('opens file dialog when upload button is clicked', async () => {
    const user = userEvent.setup()
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const uploadButton = screen.getByRole('button')
    
    // Mock the file input click
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const clickSpy = jest.spyOn(fileInput, 'click').mockImplementation(() => {})
    
    await user.click(uploadButton)
    
    expect(clickSpy).toHaveBeenCalled()
    
    clickSpy.mockRestore()
  })

  it('handles file selection and upload', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
        onUploadStart={mockOnUploadStart}
        onUploadEnd={mockOnUploadEnd}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    
    // Mock file selection
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(mockOnUploadStart).toHaveBeenCalled()
    })
    
    // Simulate successful upload
    const loadHandler = mockXHR.addEventListener.mock.calls.find(call => call[0] === 'load')?.[1]
    if (loadHandler) {
      loadHandler()
    }
    
    await waitFor(() => {
      expect(mockOnFileUploaded).toHaveBeenCalledWith({
        id: 'msg-1',
        conversation_id: 'conv-1',
        sender_id: 'user-1',
        message_type: 'image',
        content: 'test-image.jpg',
        metadata: {
          file_info: {
            file_url: 'https://example.com/test-image.jpg',
            original_filename: 'test-image.jpg',
            file_size: 1024
          }
        },
        created_at: '2024-01-01T12:00:00Z',
        is_read: false
      })
    })
    
    expect(mockOnUploadEnd).toHaveBeenCalled()
  })

  it('shows upload progress', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(screen.getByText('test-image.jpg')).toBeInTheDocument()
    })
    
    // Simulate progress event
    const progressHandler = mockXHR.upload.addEventListener.mock.calls.find(call => call[0] === 'progress')?.[1]
    if (progressHandler) {
      progressHandler({
        lengthComputable: true,
        loaded: 512,
        total: 1024
      })
    }
    
    await waitFor(() => {
      // Should show progress bar at 50%
      const progressBar = document.querySelector('[role="progressbar"]')
      expect(progressBar).toBeInTheDocument()
    })
  })

  it('validates file size', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    // Create a file larger than 10MB
    const largeFile = new File(['x'.repeat(11 * 1024 * 1024)], 'large-file.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [largeFile],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(mockToast).toHaveBeenCalledWith({
        title: "Invalid File",
        description: "File size must be less than 10MB",
        variant: "destructive
      })
    })
  })

  it('validates file type', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const invalidFile = new File(['test content'], 'test.exe', { type: 'application/x-executable' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [invalidFile],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(mockToast).toHaveBeenCalledWith({
        title: "Invalid File",
        description: "File type not supported",
        variant: "destructive
      })
    })
  })

  it('shows image preview for image files', async () => {
    // Mock FileReader
    const mockFileReader = {
      readAsDataURL: jest.fn(),
      onload: null,
      onerror: null,
      result: 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD'
    }
    
    ;(global as any).FileReader = jest.fn(() => mockFileReader)
    
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const imageFile = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [imageFile],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    // Simulate FileReader onload
    if (mockFileReader.onload) {
      mockFileReader.onload({ target: { result: mockFileReader.result } } as any)
    }
    
    await waitFor(() => {
      const previewImage = screen.getByAltText('test-image.jpg')
      expect(previewImage).toBeInTheDocument()
      expect(previewImage).toHaveAttribute('src', mockFileReader.result)
    })
  })

  it('handles upload error', async () => {
    mockXHR.status = 500
    
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
        onUploadEnd={mockOnUploadEnd}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(screen.getByText('test-image.jpg')).toBeInTheDocument()
    })
    
    // Simulate upload error
    const loadHandler = mockXHR.addEventListener.mock.calls.find(call => call[0] === 'load')?.[1]
    if (loadHandler) {
      loadHandler()
    }
    
    await waitFor(() => {
      expect(screen.getByText('Upload failed (500)')).toBeInTheDocument()
    })
    
    expect(mockOnUploadEnd).toHaveBeenCalled()
  })

  it('handles network error', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
        onUploadEnd={mockOnUploadEnd}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(screen.getByText('test-image.jpg')).toBeInTheDocument()
    })
    
    // Simulate network error
    const errorHandler = mockXHR.addEventListener.mock.calls.find(call => call[0] === 'error')?.[1]
    if (errorHandler) {
      errorHandler()
    }
    
    await waitFor(() => {
      expect(screen.getByText('Network error')).toBeInTheDocument()
    })
    
    expect(mockOnUploadEnd).toHaveBeenCalled()
  })

  it('allows removing uploading files', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(screen.getByText('test-image.jpg')).toBeInTheDocument()
    })
    
    const removeButton = screen.getByRole('button', { name: /remove/i }) || 
                        document.querySelector('button[class*="h-6 w-6"]')
    
    if (removeButton) {
      fireEvent.click(removeButton)
      
      await waitFor(() => {
        expect(screen.queryByText('test-image.jpg')).not.toBeInTheDocument()
      })
    }
  })

  it('handles drag and drop', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const file = new File(['test content'], 'test-image.jpg', { type: 'image/jpeg' })
    const dropEvent = new Event('drop', { bubbles: true })
    Object.defineProperty(dropEvent, 'dataTransfer', {
      value: {
        files: [file]
      }
    })
    
    const component = screen.getByRole('button').closest('div')
    if (component) {
      fireEvent(component, dropEvent)
      
      await waitFor(() => {
        expect(screen.getByText('test-image.jpg')).toBeInTheDocument()
      })
    }
  })

  it('shows drag overlay when dragging files', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const dragOverEvent = new Event('dragover', { bubbles: true })
    const component = screen.getByRole('button').closest('div')
    
    if (component) {
      fireEvent(component, dragOverEvent)
      
      await waitFor(() => {
        expect(screen.getByText('Drop files here to upload')).toBeInTheDocument()
      })
    }
  })

  it('is disabled when disabled prop is true', () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
        disabled={true}
      />
    )
    
    const uploadButton = screen.getByRole('button')
    expect(uploadButton).toBeDisabled()
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    expect(fileInput).toBeDisabled()
  })

  it('handles multiple file selection', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file1 = new File(['test content 1'], 'test-image-1.jpg', { type: 'image/jpeg' })
    const file2 = new File(['test content 2'], 'test-image-2.jpg', { type: 'image/jpeg' })
    
    Object.defineProperty(fileInput, 'files', {
      value: [file1, file2],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(screen.getByText('test-image-1.jpg')).toBeInTheDocument()
      expect(screen.getByText('test-image-2.jpg')).toBeInTheDocument()
    })
  })

  it('formats file size correctly', async () => {
    render(
      <FileUpload
        conversationId="conv-1
        onFileUploaded={mockOnFileUploaded}
      />
    )
    
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['x'.repeat(1536)], 'test-file.txt', { type: 'text/plain' }) // 1.5KB
    
    Object.defineProperty(fileInput, 'files', {
      value: [file],
      writable: false
    })
    
    fireEvent.change(fileInput)
    
    await waitFor(() => {
      expect(screen.getByText('1.5 KB')).toBeInTheDocument()
    })
  })
})
