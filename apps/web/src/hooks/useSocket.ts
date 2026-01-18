import { useEffect, useRef, useState, useCallback } from 'react'
import { io, Socket } from 'socket.io-client'
import { useAuth } from '@/providers/auth-provider'

interface SocketEvents {
  // Connection events
  connect: () => void
  disconnect: () => void
  connect_error: (error: any) => void
  
  // Chat events
  new_message: (message: any) => void
  message_sent: (message: any) => void
  messages_read: (data: { conversation_id: string; reader_id: string }) => void
  user_typing_start: (data: { user_id: string; conversation_id: string }) => void
  user_typing_stop: (data: { user_id: string; conversation_id: string }) => void
  
  // Conversation events
  joined_conversation: (data: { conversation_id: string }) => void
  left_conversation: (data: { conversation_id: string }) => void
  conversation_blocked: (data: { conversation_id: string; blocked_by: string }) => void
  
  // Reactions
  message_reaction: (data: any) => void
  reaction_removed: (data: any) => void
  
  // General
  error: (error: { message: string }) => void
  pong: (data: { timestamp: string }) => void
}

interface UseSocketReturn {
  socket: Socket | null
  isConnected: boolean
  connectionError: string | null
  
  // Connection management
  connect: () => void
  disconnect: () => void
  
  // Chat operations
  joinConversation: (conversationId: string) => void
  leaveConversation: (conversationId: string) => void
  sendMessage: (conversationId: string, content: string, messageType?: string) => void
  startTyping: (conversationId: string) => void
  stopTyping: (conversationId: string) => void
  markMessagesRead: (conversationId: string, messageIds?: string[]) => void
  
  // Event listeners
  on: <K extends keyof SocketEvents>(event: K, callback: SocketEvents[K]) => void
  off: <K extends keyof SocketEvents>(event: K, callback?: SocketEvents[K]) => void
}

const SOCKET_URL = process.env.NEXT_PUBLIC_API_URL?.replace('/api/v1', '') || 'http://localhost:8000'
const WS_PATH = '/ws/socket.io'

export function useSocket(): UseSocketReturn {
  const { user, getValidToken } = useAuth()
  const [isConnected, setIsConnected] = useState(false)
  const [connectionError, setConnectionError] = useState<string | null>(null)
  const socketRef = useRef<Socket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const typingTimeoutRef = useRef<Record<string, NodeJS.Timeout>>({})

  const connect = useCallback(async () => {
    if (socketRef.current?.connected || !user) {
      return
    }

    try {
      // Get valid auth token
      const token = await getValidToken()
      if (!token) {
        setConnectionError('No valid authentication token')
        return
      }

      // Create socket connection
      const socket = io(SOCKET_URL, {
        path: WS_PATH,
        auth: { token },
        transports: ['websocket', 'polling'],
        upgrade: true,
        rememberUpgrade: true,
        timeout: 20000,
        reconnection: true,
        reconnectionDelay: 1000,
        reconnectionDelayMax: 5000,
        reconnectionAttempts: 5
      })

      // Connection event handlers
      socket.on('connect', () => {
        console.log('✅ Socket connected')
        setIsConnected(true)
        setConnectionError(null)
        
        // Clear reconnection timeout
        if (reconnectTimeoutRef.current) {
          clearTimeout(reconnectTimeoutRef.current)
          reconnectTimeoutRef.current = null
        }
      })

      socket.on('disconnect', (reason) => {
        console.log('❌ Socket disconnected:', reason)
        setIsConnected(false)
        
        // Auto-reconnect on unexpected disconnection
        if (reason === 'io server disconnect') {
          // Server initiated disconnect, don't reconnect automatically
          setConnectionError('Disconnected by server')
        } else {
          // Client-side disconnect, try to reconnect
          reconnectTimeoutRef.current = setTimeout(() => {
            if (!socketRef.current?.connected) {
              connect()
            }
          }, 2000)
        }
      })

      socket.on('connect_error', (error) => {
        console.error('❌ Socket connection error:', error)
        setIsConnected(false)
        setConnectionError(error.message || 'Connection failed')
      })

      // Chat event handlers with error handling
      socket.on('error', (error) => {
        console.error('❌ Socket error:', error)
        setConnectionError(error.message || 'Socket error')
      })

      socketRef.current = socket

    } catch (error) {
      console.error('❌ Socket setup error:', error)
      setConnectionError('Failed to initialize socket connection')
    }
  }, [user, getValidToken])

  const disconnect = useCallback(() => {
    if (socketRef.current) {
      socketRef.current.disconnect()
      socketRef.current = null
      setIsConnected(false)
      setConnectionError(null)
      
      // Clear timeouts
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
        reconnectTimeoutRef.current = null
      }
      
      Object.values(typingTimeoutRef.current).forEach(timeout => {
        clearTimeout(timeout)
      })
      typingTimeoutRef.current = {}
    }
  }, [])

  // Chat operations
  const joinConversation = useCallback((conversationId: string) => {
    if (socketRef.current?.connected) {
      socketRef.current.emit('join_conversation', { conversation_id: conversationId })
    }
  }, [])

  const leaveConversation = useCallback((conversationId: string) => {
    if (socketRef.current?.connected) {
      socketRef.current.emit('leave_conversation', { conversation_id: conversationId })
    }
  }, [])

  const sendMessage = useCallback((
    conversationId: string, 
    content: string, 
    messageType: string = 'text'
  ) => {
    if (socketRef.current?.connected && content.trim()) {
      socketRef.current.emit('send_message', {
        conversation_id: conversationId,
        content: content.trim(),
        message_type: messageType,
        metadata: {}
      })
    }
  }, [])

  const startTyping = useCallback((conversationId: string) => {
    if (socketRef.current?.connected) {
      socketRef.current.emit('typing_start', { conversation_id: conversationId })
      
      // Auto-stop typing after 3 seconds of inactivity
      if (typingTimeoutRef.current[conversationId]) {
        clearTimeout(typingTimeoutRef.current[conversationId])
      }
      
      typingTimeoutRef.current[conversationId] = setTimeout(() => {
        stopTyping(conversationId)
      }, 3000)
    }
  }, [])

  const stopTyping = useCallback((conversationId: string) => {
    if (socketRef.current?.connected) {
      socketRef.current.emit('typing_stop', { conversation_id: conversationId })
      
      if (typingTimeoutRef.current[conversationId]) {
        clearTimeout(typingTimeoutRef.current[conversationId])
        delete typingTimeoutRef.current[conversationId]
      }
    }
  }, [])

  const markMessagesRead = useCallback((conversationId: string, messageIds?: string[]) => {
    if (socketRef.current?.connected) {
      socketRef.current.emit('mark_messages_read', {
        conversation_id: conversationId,
        message_ids: messageIds || []
      })
    }
  }, [])

  // Event listener management
  const on = useCallback(<K extends keyof SocketEvents>(
    event: K, 
    callback: SocketEvents[K]
  ) => {
    if (socketRef.current) {
      socketRef.current.on(event, callback as any)
    }
  }, [])

  const off = useCallback(<K extends keyof SocketEvents>(
    event: K, 
    callback?: SocketEvents[K]
  ) => {
    if (socketRef.current) {
      if (callback) {
        socketRef.current.off(event, callback as any)
      } else {
        socketRef.current.off(event)
      }
    }
  }, [])

  // Auto-connect when user is available
  useEffect(() => {
    if (user && !socketRef.current) {
      connect()
    } else if (!user && socketRef.current) {
      disconnect()
    }
  }, [user, connect, disconnect])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      disconnect()
    }
  }, [disconnect])

  // Periodic ping to keep connection alive
  useEffect(() => {
    if (isConnected && socketRef.current) {
      const pingInterval = setInterval(() => {
        if (socketRef.current?.connected) {
          socketRef.current.emit('ping')
        }
      }, 30000) // Ping every 30 seconds

      return () => clearInterval(pingInterval)
    }
  }, [isConnected])

  return {
    socket: socketRef.current,
    isConnected,
    connectionError,
    connect,
    disconnect,
    joinConversation,
    leaveConversation,
    sendMessage,
    startTyping,
    stopTyping,
    markMessagesRead,
    on,
    off
  }
}
