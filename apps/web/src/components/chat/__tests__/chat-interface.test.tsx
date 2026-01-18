import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { ChatInterface } from '../chat-interface'
import { useSocket } from '@/hooks/useSocket'
import { useAuth } from '@/providers/auth-provider'

// Mock the hooks
jest.mock('@/hooks/useSocket')
jest.mock('@/providers/auth-provider')

const mockUseSocket = useSocket as jest.MockedFunction<typeof useSocket>
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>

describe('ChatInterface', () => {
  const mockSocketReturn = {
    socket: null,
    isConnected: false,
    connectionError: null,
    connect: jest.fn(),
    disconnect: jest.fn(),
    joinConversation: jest.fn(),
    leaveConversation: jest.fn(),
    sendMessage: jest.fn(),
    startTyping: jest.fn(),
    stopTyping: jest.fn(),
    markMessagesRead: jest.fn(),
    on: jest.fn(),
    off: jest.fn()
  }

  const mockAuthReturn = {
    user: {
      id: 'test-user-id',
      email: 'test@example.com',
      name: 'Test User',
      emailVerified: true
    },
    isLoading: false,
    isAuthenticated: true,
    signOut: jest.fn(),
    refreshUser: jest.fn(),
    getValidToken: jest.fn().mockResolvedValue('test-token')
  }

  beforeEach(() => {
    mockUseSocket.mockReturnValue(mockSocketReturn)
    mockUseAuth.mockReturnValue(mockAuthReturn)
  })

  afterEach(() => {
    jest.clearAllMocks()
  })

  it('renders chat interface correctly', () => {
    render(<ChatInterface conversationId="test-conv-id" />)
    
    expect(screen.getByRole('textbox')).toBeInTheDocument()
    expect(screen.getByText('Enviar')).toBeInTheDocument()
  })

  it('sends message when send button is clicked', async () => {
    render(<ChatInterface conversationId="test-conv-id" />)
    
    const input = screen.getByRole('textbox')
    const sendButton = screen.getByText('Enviar')
    
    fireEvent.change(input, { target: { value: 'Test message' } })
    fireEvent.click(sendButton)
    
    await waitFor(() => {
      expect(mockSocketReturn.sendMessage).toHaveBeenCalledWith(
        'test-conv-id',
        'Test message'
      )
    })
  })

  it('shows connection status', () => {
    mockUseSocket.mockReturnValue({
      ...mockSocketReturn,
      isConnected: true
    })
    
    render(<ChatInterface conversationId="test-conv-id" />)
    
    // Should show connected status indicator
    expect(screen.getByText(/conectado/i)).toBeInTheDocument()
  })

  it('displays error when connection fails', () => {
    mockUseSocket.mockReturnValue({
      ...mockSocketReturn,
      connectionError: 'Connection failed'
    })
    
    render(<ChatInterface conversationId="test-conv-id" />)
    
    expect(screen.getByText(/connection failed/i)).toBeInTheDocument()
  })

  it('handles typing indicators', async () => {
    render(<ChatInterface conversationId="test-conv-id" />)
    
    const input = screen.getByRole('textbox')
    
    fireEvent.change(input, { target: { value: 'Typing...' } })
    
    await waitFor(() => {
      expect(mockSocketReturn.startTyping).toHaveBeenCalledWith('test-conv-id')
    })
  })
})
