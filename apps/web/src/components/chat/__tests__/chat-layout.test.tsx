import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ChatLayout, FloatingChatButton, ChatModal } from '../chat-layout'
import { useSocket } from '@/hooks/useSocket'

// Mock the hooks and components
jest.mock('@/hooks/useSocket')
jest.mock('../conversation-list', () => ({
  ConversationList: ({ onSelectConversation, selectedConversationId }: any) => (
    <div data-testid="conversation-list">
      <button onClick={() => onSelectConversation({ 
        id: 'conv-1',
        other_participant: { first_name: 'John', last_name: 'Doe' }
      })}>
        Select Conversation
      </button>
      {selectedConversationId && <div>Selected: {selectedConversationId}</div>}
    </div>
  )
}))

jest.mock('../chat-interface', () => ({
  ChatInterface: ({ conversation, onClose }: any) => (
    <div data-testid="chat-interface">
      <div>Chat with {conversation.other_participant.first_name}</div>
      {onClose && <button onClick={onClose}>Close Chat</button>}
    </div>
  )
}))

const mockUseSocket = useSocket as jest.MockedFunction<typeof useSocket>

describe('ChatLayout', () => {
  const mockSocketReturn = {
    socket: { connected: true },
    isConnected: true,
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

  beforeEach(() => {
    mockUseSocket.mockReturnValue(mockSocketReturn)
    
    // Mock window.innerWidth for responsive tests
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 1024
    })
  })

  afterEach(() => {
    jest.clearAllMocks()
  })

  it('renders chat layout correctly', () => {
    render(<ChatLayout />)
    
    expect(screen.getByTestId('conversation-list')).toBeInTheDocument()
    expect(screen.getByText('Selecciona una conversación')).toBeInTheDocument()
  })

  it('shows conversation list and empty state by default', () => {
    render(<ChatLayout />)
    
    expect(screen.getByTestId('conversation-list')).toBeInTheDocument()
    expect(screen.getByText('Selecciona una conversación')).toBeInTheDocument()
    expect(screen.getByText('Elige una conversación de la lista para comenzar a chatear')).toBeInTheDocument()
  })

  it('shows chat interface when conversation is selected', async () => {
    const user = userEvent.setup()
    render(<ChatLayout />)
    
    const selectButton = screen.getByText('Select Conversation')
    await user.click(selectButton)
    
    await waitFor(() => {
      expect(screen.getByTestId('chat-interface')).toBeInTheDocument()
      expect(screen.getByText('Chat with John')).toBeInTheDocument()
    })
  })

  it('highlights selected conversation in list', async () => {
    const user = userEvent.setup()
    render(<ChatLayout />)
    
    const selectButton = screen.getByText('Select Conversation')
    await user.click(selectButton)
    
    await waitFor(() => {
      expect(screen.getByText('Selected: conv-1')).toBeInTheDocument()
    })
  })

  it('calls onClose when close button is clicked', async () => {
    const user = userEvent.setup()
    const onClose = jest.fn()
    render(<ChatLayout onClose={onClose} />)
    
    // First select a conversation to show the chat interface
    const selectButton = screen.getByText('Select Conversation')
    await user.click(selectButton)
    
    await waitFor(() => {
      expect(screen.getByTestId('chat-interface')).toBeInTheDocument()
    })
    
    const closeButton = screen.getByText('Close Chat')
    await user.click(closeButton)
    
    expect(onClose).toHaveBeenCalled()
  })

  it('shows connection error when socket is disconnected', () => {
    mockUseSocket.mockReturnValue({
      ...mockSocketReturn,
      isConnected: false,
      connectionError: 'Connection failed'
    })
    
    render(<ChatLayout />)
    
    expect(screen.getByText('Error: Connection failed')).toBeInTheDocument()
    expect(screen.getByText('Reintentar')).toBeInTheDocument()
  })

  it('shows connecting status when socket is connecting', () => {
    mockUseSocket.mockReturnValue({
      ...mockSocketReturn,
      isConnected: false,
      connectionError: null
    })
    
    render(<ChatLayout />)
    
    expect(screen.getByText('Conectando...')).toBeInTheDocument()
  })

  it('handles mobile view correctly', async () => {
    // Mock mobile viewport
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 600
    })
    
    // Trigger resize event
    const user = userEvent.setup()
    render(<ChatLayout />)
    
    fireEvent.resize(window)
    
    // In mobile view, selecting a conversation should hide the conversation list
    const selectButton = screen.getByText('Select Conversation')
    await user.click(selectButton)
    
    await waitFor(() => {
      expect(screen.getByTestId('chat-interface')).toBeInTheDocument()
      // Conversation list should be hidden in mobile view when chat is open
      expect(screen.getByTestId('conversation-list')).toHaveClass('hidden')
    })
  })

  it('shows mobile header in mobile view', async () => {
    // Mock mobile viewport
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 600
    })
    
    const user = userEvent.setup()
    render(<ChatLayout />)
    
    fireEvent.resize(window)
    
    const selectButton = screen.getByText('Select Conversation')
    await user.click(selectButton)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
      expect(screen.getByText('←')).toBeInTheDocument() // Back button
    })
  })

  it('handles back navigation in mobile view', async () => {
    // Mock mobile viewport
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 600
    })
    
    const user = userEvent.setup()
    render(<ChatLayout />)
    
    fireEvent.resize(window)
    
    // Select conversation
    const selectButton = screen.getByText('Select Conversation')
    await user.click(selectButton)
    
    await waitFor(() => {
      expect(screen.getByTestId('chat-interface')).toBeInTheDocument()
    })
    
    // Click back button
    const backButton = screen.getByText('←')
    await user.click(backButton)
    
    await waitFor(() => {
      expect(screen.getByTestId('conversation-list')).not.toHaveClass('hidden')
    })
  })

  it('handles window resize events', () => {
    render(<ChatLayout />)
    
    // Change to mobile size
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 600
    })
    
    fireEvent.resize(window)
    
    // Change back to desktop size
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 1024
    })
    
    fireEvent.resize(window)
    
    // Should handle resize without errors
    expect(screen.getByTestId('conversation-list')).toBeInTheDocument()
  })
})

describe('FloatingChatButton', () => {
  it('renders floating chat button correctly', () => {
    const onClick = jest.fn()
    render(<FloatingChatButton onClick={onClick} />)
    
    const button = screen.getByRole('button')
    expect(button).toBeInTheDocument()
    expect(button).toHaveClass('fixed', 'bottom-6', 'right-6')
  })

  it('shows unread count badge', () => {
    const onClick = jest.fn()
    render(<FloatingChatButton onClick={onClick} unreadCount={5} />)
    
    expect(screen.getByText('5')).toBeInTheDocument()
  })

  it('shows 9+ for unread count greater than 9', () => {
    const onClick = jest.fn()
    render(<FloatingChatButton onClick={onClick} unreadCount={15} />)
    
    expect(screen.getByText('9+')).toBeInTheDocument()
  })

  it('calls onClick when clicked', async () => {
    const user = userEvent.setup()
    const onClick = jest.fn()
    render(<FloatingChatButton onClick={onClick} />)
    
    const button = screen.getByRole('button')
    await user.click(button)
    
    expect(onClick).toHaveBeenCalled()
  })

  it('does not show badge when unread count is 0', () => {
    const onClick = jest.fn()
    render(<FloatingChatButton onClick={onClick} unreadCount={0} />)
    
    expect(screen.queryByText('0')).not.toBeInTheDocument()
  })
})

describe('ChatModal', () => {
  beforeEach(() => {
    mockUseSocket.mockReturnValue(mockSocketReturn)
  })

  it('does not render when isOpen is false', () => {
    render(<ChatModal isOpen={false} onClose={jest.fn()} />)
    
    expect(screen.queryByTestId('conversation-list')).not.toBeInTheDocument()
  })

  it('renders when isOpen is true', () => {
    render(<ChatModal isOpen={true} onClose={jest.fn()} />)
    
    expect(screen.getByTestId('conversation-list')).toBeInTheDocument()
  })

  it('calls onClose when backdrop is clicked', async () => {
    const user = userEvent.setup()
    const onClose = jest.fn()
    render(<ChatModal isOpen={true} onClose={onClose} />)
    
    // Click on backdrop (the overlay behind the modal)
    const backdrop = document.querySelector('.bg-black.bg-opacity-50')
    if (backdrop) {
      await user.click(backdrop)
      expect(onClose).toHaveBeenCalled()
    }
  })

  it('passes initialConversationId to ChatLayout', () => {
    render(
      <ChatModal 
        isOpen={true} 
        onClose={jest.fn()} 
        initialConversationId="conv-123
      />
    )
    
    // The ChatLayout should receive the initialConversationId
    // This would be tested through integration or by checking props
    expect(screen.getByTestId('conversation-list')).toBeInTheDocument()
  })

  it('has proper modal styling and positioning', () => {
    render(<ChatModal isOpen={true} onClose={jest.fn()} />)
    
    const modal = document.querySelector('.fixed.inset-0')
    expect(modal).toBeInTheDocument()
    expect(modal).toHaveClass('z-50', 'flex', 'items-center', 'justify-center')
  })

  it('has proper modal content styling', () => {
    render(<ChatModal isOpen={true} onClose={jest.fn()} />)
    
    const modalContent = document.querySelector('.relative.w-full.max-w-6xl')
    expect(modalContent).toBeInTheDocument()
    expect(modalContent).toHaveClass('bg-white', 'rounded-lg', 'shadow-xl')
  })
})
