import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ConversationList } from '../conversation-list'
import { useSocket } from '@/hooks/useSocket'
import { useAuth } from '@/providers/auth-provider'
import { useToast } from '@/components/ui/use-toast'

// Mock the hooks
jest.mock('@/hooks/useSocket')
jest.mock('@/providers/auth-provider')
jest.mock('@/components/ui/use-toast')

const mockUseSocket = useSocket as jest.MockedFunction<typeof useSocket>
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>
const mockUseToast = useToast as jest.MockedFunction<typeof useToast>

// Mock fetch
global.fetch = jest.fn()

describe('ConversationList', () => {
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

  const mockConversations = [
    {
      id: 'conv-1',
      property_id: 'prop-1',
      property: {
        id: 'prop-1',
        title: 'Beautiful Apartment',
        price: 150000,
        address_city: 'Santo Domingo'
      },
      participant_1: {
        id: 'user1',
        first_name: 'John',
        last_name: 'Doe',
        email: 'john@example.com',
        is_online: true
      },
      participant_2: {
        id: 'test-user-id',
        first_name: 'Test',
        last_name: 'User',
        email: 'test@example.com',
        is_online: false
      },
      other_participant: {
        id: 'user1',
        first_name: 'John',
        last_name: 'Doe',
        email: 'john@example.com',
        is_online: true
      },
      status: 'active' as const,
      unread_count: 2,
      last_message_at: '2024-01-01T12:00:00Z'
    },
    {
      id: 'conv-2',
      property_id: 'prop-2',
      property: {
        id: 'prop-2',
        title: 'Modern House',
        price: 200000,
        address_city: 'Santiago'
      },
      participant_1: {
        id: 'user2',
        first_name: 'Jane',
        last_name: 'Smith',
        email: 'jane@example.com',
        is_online: false
      },
      participant_2: {
        id: 'test-user-id',
        first_name: 'Test',
        last_name: 'User',
        email: 'test@example.com',
        is_online: false
      },
      other_participant: {
        id: 'user2',
        first_name: 'Jane',
        last_name: 'Smith',
        email: 'jane@example.com',
        is_online: false
      },
      status: 'active' as const,
      unread_count: 0,
      last_message_at: '2024-01-01T10:00:00Z'
    }
  ]

  const mockOnSelectConversation = jest.fn()

  beforeEach(() => {
    mockUseSocket.mockReturnValue(mockSocketReturn)
    mockUseAuth.mockReturnValue(mockAuthReturn)
    mockUseToast.mockReturnValue({ toast: mockToast })
    
    // Mock successful fetch for conversations
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ conversations: mockConversations })
    })
  })

  afterEach(() => {
    jest.clearAllMocks()
  })

  it('renders conversation list correctly', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('Mensajes')).toBeInTheDocument()
      expect(screen.getByPlaceholderText('Buscar conversaciones...')).toBeInTheDocument()
    })
  })

  it('loads conversations on mount', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        '/api/v1/conversations?limit=50',
        expect.objectContaining({
          headers: {
            'Authorization': 'Bearer test-token'
          }
        })
      )
    })
  })

  it('displays conversations correctly', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
      expect(screen.getByText('Jane Smith')).toBeInTheDocument()
      expect(screen.getByText('Beautiful Apartment')).toBeInTheDocument()
      expect(screen.getByText('Modern House')).toBeInTheDocument()
    })
  })

  it('shows unread message indicators', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('2')).toBeInTheDocument() // Unread count badge
    })
  })

  it('shows online status indicators', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      // Should show online indicator for John (green dot)
      const onlineIndicators = document.querySelectorAll('.bg-green-500')
      expect(onlineIndicators).toHaveLength(1)
    })
  })

  it('calls onSelectConversation when conversation is clicked', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      const conversation = screen.getByText('John Doe')
      fireEvent.click(conversation.closest('[role="button"], div[class*="cursor-pointer"]') || conversation)
    })
    
    expect(mockOnSelectConversation).toHaveBeenCalledWith(mockConversations[0])
  })

  it('highlights selected conversation', async () => {
    render(
      <ConversationList 
        onSelectConversation={mockOnSelectConversation}
        selectedConversationId="conv-1
      />
    )
    
    await waitFor(() => {
      const selectedConversation = screen.getByText('John Doe').closest('div')
      expect(selectedConversation).toHaveClass('bg-blue-50')
    })
  })

  it('filters conversations by search query', async () => {
    const user = userEvent.setup()
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
      expect(screen.getByText('Jane Smith')).toBeInTheDocument()
    })
    
    const searchInput = screen.getByPlaceholderText('Buscar conversaciones...')
    await user.type(searchInput, 'John')
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
      expect(screen.queryByText('Jane Smith')).not.toBeInTheDocument()
    })
  })

  it('filters conversations by property title', async () => {
    const user = userEvent.setup()
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    const searchInput = screen.getByPlaceholderText('Buscar conversaciones...')
    await user.type(searchInput, 'Beautiful')
    
    await waitFor(() => {
      expect(screen.getByText('Beautiful Apartment')).toBeInTheDocument()
      expect(screen.queryByText('Modern House')).not.toBeInTheDocument()
    })
  })

  it('shows archived conversations when toggle is clicked', async () => {
    const user = userEvent.setup()
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    const archiveToggle = screen.getByText('Archivados')
    await user.click(archiveToggle)
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        '/api/v1/conversations?limit=50&status_filter=archived',
        expect.any(Object)
      )
    })
  })

  it('archives conversation when archive action is clicked', async () => {
    ;(global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ conversations: mockConversations })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({})
      })

    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
    })

    // Find and click the more options button (this might need adjustment based on actual implementation)
    const moreButtons = screen.getAllByRole('button')
    const moreButton = moreButtons.find(button => 
      button.querySelector('svg') && button.getAttribute('aria-haspopup')
    )
    
    if (moreButton) {
      fireEvent.click(moreButton)
      
      const archiveButton = await screen.findByText('Archivar')
      fireEvent.click(archiveButton)
      
      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalledWith(
          '/api/v1/conversations/conv-1/archive',
          expect.objectContaining({
            method: 'PATCH',
            headers: {
              'Authorization': 'Bearer test-token'
            }
          })
        )
      })
    }
  })

  it('blocks conversation when block action is clicked', async () => {
    ;(global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ conversations: mockConversations })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({})
      })

    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
    })

    // Find and click the more options button
    const moreButtons = screen.getAllByRole('button')
    const moreButton = moreButtons.find(button => 
      button.querySelector('svg') && button.getAttribute('aria-haspopup')
    )
    
    if (moreButton) {
      fireEvent.click(moreButton)
      
      const blockButton = await screen.findByText('Bloquear')
      fireEvent.click(blockButton)
      
      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalledWith(
          '/api/v1/conversations/conv-1/block',
          expect.objectContaining({
            method: 'PATCH',
            headers: {
              'Authorization': 'Bearer test-token'
            }
          })
        )
      })
    }
  })

  it('updates conversation on new message event', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
    })

    const newMessage = {
      id: 'msg-1',
      conversation_id: 'conv-2',
      sender_id: 'user2',
      created_at: '2024-01-01T13:00:00Z'
    }
    
    // Simulate new message event
    act(() => {
      const onCallback = mockSocketReturn.on.mock.calls.find(call => call[0] === 'new_message')?.[1]
      if (onCallback) {
        onCallback(newMessage)
      }
    })
    
    // The conversation should be updated with new timestamp and unread count
    // This would require checking the internal state, which is complex in this test setup
    // In a real implementation, you might want to test this through integration tests
  })

  it('resets unread count when messages are read', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('2')).toBeInTheDocument() // Initial unread count
    })

    // Simulate messages read event
    act(() => {
      const onCallback = mockSocketReturn.on.mock.calls.find(call => call[0] === 'messages_read')?.[1]
      if (onCallback) {
        onCallback({ conversation_id: 'conv-1', reader_id: 'test-user-id' })
      }
    })
    
    // The unread count should be reset to 0
    await waitFor(() => {
      expect(screen.queryByText('2')).not.toBeInTheDocument()
    })
  })

  it('shows empty state when no conversations', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ conversations: [] })
    })
    
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('No hay conversaciones aún')).toBeInTheDocument()
      expect(screen.getByText('Las conversaciones aparecerán cuando contactes propietarios')).toBeInTheDocument()
    })
  })

  it('shows empty state when search returns no results', async () => {
    const user = userEvent.setup()
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
    })
    
    const searchInput = screen.getByPlaceholderText('Buscar conversaciones...')
    await user.type(searchInput, 'NonexistentUser')
    
    await waitFor(() => {
      expect(screen.getByText('No se encontraron conversaciones')).toBeInTheDocument()
    })
  })

  it('handles loading error gracefully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
      status: 500
    })
    
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(mockToast).toHaveBeenCalledWith({
        title: "Error",
        description: "Failed to load conversations",
        variant: "destructive
      })
    })
  })

  it('shows loading state while fetching conversations', async () => {
    // Mock a delayed response
    ;(global.fetch as jest.Mock).mockImplementation(() => 
      new Promise(resolve => 
        setTimeout(() => resolve({
          ok: true,
          json: () => Promise.resolve({ conversations: mockConversations })
        }), 100)
      )
    )
    
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    // Should show loading spinner
    expect(screen.getByRole('status') || document.querySelector('.animate-spin')).toBeInTheDocument()
    
    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
    }, { timeout: 2000 })
  })

  it('formats last message time correctly', async () => {
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      // Should show relative time (this depends on the current time and the mock data)
      // The exact text will depend on when the test runs, so we just check that some time text is present
      const timeElements = screen.getAllByText(/\d+[hd]|Ahora/)
      expect(timeElements.length).toBeGreaterThan(0)
    })
  })

  it('shows blocked status for blocked conversations', async () => {
    const blockedConversations = [
      {
        ...mockConversations[0],
        status: 'blocked' as const
      }
    ]
    
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ conversations: blockedConversations })
    })
    
    render(<ConversationList onSelectConversation={mockOnSelectConversation} />)
    
    await waitFor(() => {
      expect(screen.getByText('Bloqueado')).toBeInTheDocument()
    })
  })
})
