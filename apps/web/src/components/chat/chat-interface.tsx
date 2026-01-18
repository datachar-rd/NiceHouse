'use client'

import React, { useState, useEffect, useRef, useCallback } from 'react'
import { Send, Paperclip, MoreHorizontal, Phone, Video } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Avatar } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { useSocket } from '@/hooks/useSocket'
import { useAuth } from '@/providers/auth-provider'
import { useToast } from '@/components/ui/use-toast'
import { FileUpload } from './file-upload'
import { cn } from '@/lib/utils'

interface ChatMessage {
  id: string
  conversation_id: string
  sender_id: string
  sender_name: string
  message_type: 'text' | 'image' | 'file'
  content: string
  metadata?: Record<string, any>
  created_at: string
  is_read: boolean
}

interface ChatParticipant {
  id: string
  first_name: string
  last_name: string
  email: string
  profile_image_url?: string
  is_online?: boolean
}

interface Conversation {
  id: string
  property_id: string
  property: {
    id: string
    title: string
    price?: number
    address_city?: string
  }
  participant_1: ChatParticipant
  participant_2: ChatParticipant
  other_participant: ChatParticipant
  status: 'active' | 'archived' | 'blocked'
  unread_count: number
  last_message_at?: string
}

interface ChatInterfaceProps {
  conversation: Conversation
  onClose?: () => void
  className?: string
}

export function ChatInterface({ conversation, onClose, className }: ChatInterfaceProps) {
  const { user, getValidToken } = useAuth()
  const { toast } = useToast()
  const { 
    socket, 
    isConnected, 
    joinConversation, 
    leaveConversation, 
    sendMessage, 
    startTyping, 
    stopTyping, 
    markMessagesRead,
    on, 
    off 
  } = useSocket()
  
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [newMessage, setNewMessage] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isSending, setIsSending] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [otherUserTyping, setOtherUserTyping] = useState(false)
  const [otherUserOnline, setOtherUserOnline] = useState(false)
  
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const messageInputRef = useRef<HTMLInputElement>(null)
  const typingTimeoutRef = useRef<NodeJS.Timeout | null>(null)

  // Scroll to bottom when new messages arrive
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  // Load conversation messages
  const loadMessages = useCallback(async () => {
    try {
      setIsLoading(true)
      const response = await fetch(
        `/api/v1/chat/conversations/${conversation.id}/messages?limit=50`,
        {
          headers: {
            'Authorization': `Bearer ${await getValidToken()}`
          }
        }
      )
      
      if (response.ok) {
        const data = await response.json()
        setMessages(data.messages || [])
        
        // Mark messages as read
        markMessagesRead(conversation.id)
      } else {
        toast({
          title: "Error",
          description: "Failed to load messages",
          variant: "destructive"
        })
      }
    } catch (error) {
      console.error('Failed to load messages:', error)
      toast({
        title: "Error",
        description: "Failed to load messages",
        variant: "destructive"
      })
    } finally {
      setIsLoading(false)
    }
  }, [conversation.id, markMessagesRead, toast])

  // Handle sending message
  const handleSendMessage = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!newMessage.trim() || isSending || !isConnected) {
      return
    }

    setIsSending(true)
    stopTyping(conversation.id)
    
    try {
      sendMessage(conversation.id, newMessage.trim())
      setNewMessage('')
      
      // Focus back to input
      setTimeout(() => {
        messageInputRef.current?.focus()
      }, 100)
      
    } catch (error) {
      console.error('Failed to send message:', error)
      toast({
        title: "Error",
        description: "Failed to send message",
        variant: "destructive"
      })
    } finally {
      setIsSending(false)
    }
  }, [newMessage, isSending, isConnected, conversation.id, sendMessage, stopTyping, toast])

  // Handle typing indicators
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setNewMessage(value)
    
    // Send typing indicator
    if (value.trim() && isConnected) {
      startTyping(conversation.id)
      
      // Clear previous timeout
      if (typingTimeoutRef.current) {
        clearTimeout(typingTimeoutRef.current)
      }
      
      // Stop typing after 1 second of inactivity
      typingTimeoutRef.current = setTimeout(() => {
        stopTyping(conversation.id)
      }, 1000)
    } else {
      stopTyping(conversation.id)
    }
  }, [isConnected, conversation.id, startTyping, stopTyping])

  // Socket event handlers
  useEffect(() => {
    if (!socket || !isConnected) return

    const handleNewMessage = (message: ChatMessage) => {
      if (message.conversation_id === conversation.id) {
        setMessages(prev => [...prev, message])
        
        // Mark as read if not from current user
        if (message.sender_id !== user?.id) {
          markMessagesRead(conversation.id, [message.id])
        }
        
        setTimeout(scrollToBottom, 100)
      }
    }

    const handleMessageSent = (message: ChatMessage) => {
      if (message.conversation_id === conversation.id) {
        // Update optimistic message with server response
        setMessages(prev => {
          const existing = prev.find(m => m.id === message.id)
          if (!existing) {
            return [...prev, message]
          }
          return prev.map(m => m.id === message.id ? message : m)
        })
        setTimeout(scrollToBottom, 100)
      }
    }

    const handleTypingStart = (data: { user_id: string; conversation_id: string }) => {
      if (data.conversation_id === conversation.id && data.user_id !== user?.id) {
        setOtherUserTyping(true)
      }
    }

    const handleTypingStop = (data: { user_id: string; conversation_id: string }) => {
      if (data.conversation_id === conversation.id && data.user_id !== user?.id) {
        setOtherUserTyping(false)
      }
    }

    const handleMessagesRead = (data: { conversation_id: string; reader_id: string }) => {
      if (data.conversation_id === conversation.id && data.reader_id !== user?.id) {
        // Mark messages as read
        setMessages(prev => 
          prev.map(msg => 
            msg.sender_id === user?.id ? { ...msg, is_read: true } : msg
          )
        )
      }
    }

    // Register event handlers
    on('new_message', handleNewMessage)
    on('message_sent', handleMessageSent)
    on('user_typing_start', handleTypingStart)
    on('user_typing_stop', handleTypingStop)
    on('messages_read', handleMessagesRead)

    return () => {
      off('new_message', handleNewMessage)
      off('message_sent', handleMessageSent)
      off('user_typing_start', handleTypingStart)
      off('user_typing_stop', handleTypingStop)
      off('messages_read', handleMessagesRead)
    }
  }, [socket, isConnected, conversation.id, user?.id, markMessagesRead, scrollToBottom, on, off])

  // Join conversation when component mounts
  useEffect(() => {
    if (isConnected && conversation.id) {
      joinConversation(conversation.id)
      loadMessages()
    }

    return () => {
      if (conversation.id) {
        leaveConversation(conversation.id)
      }
    }
  }, [isConnected, conversation.id, joinConversation, leaveConversation, loadMessages])

  // Auto-scroll on new messages
  useEffect(() => {
    scrollToBottom()
  }, [messages, scrollToBottom])

  // Format message timestamp
  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp)
    const now = new Date()
    
    if (date.toDateString() === now.toDateString()) {
      return date.toLocaleTimeString('es-DO', { 
        hour: '2-digit', 
        minute: '2-digit',
        hour12: true 
      })
    }
    
    return date.toLocaleDateString('es-DO', { 
      month: 'short', 
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const otherParticipant = conversation.other_participant

  return (
    <div className={cn("flex flex-col h-full bg-white border rounded-lg shadow-sm", className)}>
      {/* Chat Header */}
      <div className="flex items-center justify-between p-4 border-b bg-gray-50">
        <div className="flex items-center space-x-3">
          <Avatar className="h-10 w-10">
            <img 
              src={otherParticipant.profile_image_url || `/api/avatar/${otherParticipant.id}`} 
              alt={`${otherParticipant.first_name} ${otherParticipant.last_name}`}
              className="h-full w-full object-cover"
            />
          </Avatar>
          <div>
            <h3 className="font-semibold text-gray-900">
              {otherParticipant.first_name} {otherParticipant.last_name}
            </h3>
            <div className="flex items-center space-x-2">
              <Badge 
                variant={otherUserOnline ? "default" : "secondary"}
                className="text-xs"
              >
                {otherUserOnline ? "En línea" : "Desconectado"}
              </Badge>
              {!isConnected && (
                <Badge variant="destructive" className="text-xs">
                  Desconectado
                </Badge>
              )}
            </div>
          </div>
        </div>
        
        <div className="flex items-center space-x-2">
          <Button variant="ghost" size="sm">
            <Phone className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="sm">
            <Video className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="sm">
            <MoreHorizontal className="h-4 w-4" />
          </Button>
          {onClose && (
            <Button variant="ghost" size="sm" onClick={onClose}>
              ✕
            </Button>
          )}
        </div>
      </div>

      {/* Property Context */}
      <div className="p-3 bg-blue-50 border-b">
        <p className="text-sm text-blue-800">
          Conversación sobre: <span className="font-semibold">{conversation.property.title}</span>
        </p>
        {conversation.property.address_city && (
          <p className="text-xs text-blue-600">
            {conversation.property.address_city}
            {conversation.property.price && (
              <span className="ml-2">• DOP ${conversation.property.price.toLocaleString()}</span>
            )}
          </p>
        )}
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {isLoading ? (
          <div className="flex justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
          </div>
        ) : messages.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <p>No hay mensajes aún.</p>
            <p className="text-sm mt-1">¡Envía un mensaje para comenzar la conversación!</p>
          </div>
        ) : (
          messages.map((message) => (
            <MessageBubble
              key={message.id}
              message={message}
              isOwn={message.sender_id === user?.id}
              formatTime={formatTime}
            />
          ))
        )}
        
        {/* Typing Indicator */}
        {otherUserTyping && (
          <div className="flex items-center space-x-2 text-gray-500">
            <div className="flex space-x-1">
              <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
              <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0.2s]" />
              <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0.4s]" />
            </div>
            <span className="text-sm">{otherParticipant.first_name} está escribiendo...</span>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Message Input */}
      <div className="p-4 border-t bg-gray-50">
        <form onSubmit={handleSendMessage} className="flex items-end space-x-2">
          <FileUpload
            conversationId={conversation.id}
            onFileUploaded={(message) => {
              setMessages(prev => [...prev, message])
              setTimeout(scrollToBottom, 100)
            }}
            onUploadStart={() => setIsUploading(true)}
            onUploadEnd={() => setIsUploading(false)}
            disabled={!isConnected || conversation.status === 'blocked'}
            className="mb-2"
          />
          
          <div className="flex-1">
            <Input
              ref={messageInputRef}
              value={newMessage}
              onChange={handleInputChange}
              placeholder={
                !isConnected 
                  ? "Conectando..." 
                  : conversation.status === 'blocked' 
                    ? "Conversación bloqueada"
                    : "Escribe un mensaje..."
              }
              disabled={!isConnected || isSending || conversation.status === 'blocked'}
              className="resize-none"
              maxLength={2000}
            />
          </div>
          
          <Button
            type="submit"
            disabled={!newMessage.trim() || !isConnected || isSending || isUploading || conversation.status === 'blocked'}
            size="sm"
            className="mb-2"
          >
            {isSending || isUploading ? (
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </form>
        
        {/* Character count */}
        {newMessage.length > 1800 && (
          <p className="text-xs text-gray-500 mt-1 text-right">
            {newMessage.length}/2000
          </p>
        )}
      </div>
    </div>
  )
}

interface MessageBubbleProps {
  message: ChatMessage
  isOwn: boolean
  formatTime: (timestamp: string) => string
}

function MessageBubble({ message, isOwn, formatTime }: MessageBubbleProps) {
  const isFileMessage = message.message_type !== 'text'
  const fileInfo = message.metadata?.file_info
  
  return (
    <div className={cn(
      "flex",
      isOwn ? "justify-end" : "justify-start"
    )}>
      <div className={cn(
        "max-w-[70%] rounded-lg px-3 py-2",
        isOwn 
          ? "bg-blue-600 text-white" 
          : "bg-gray-100 text-gray-900"
      )}>
        {/* File messages */}
        {isFileMessage && fileInfo && (
          <div className="mb-2">
            {message.message_type === 'image' ? (
              <div className="relative">
                <img
                  src={fileInfo.thumbnail_url || fileInfo.file_url}
                  alt="Shared image"
                  className="rounded max-w-full h-auto max-h-64 object-cover"
                  loading="lazy"
                />
                {fileInfo.file_size && (
                  <div className="absolute bottom-1 right-1 bg-black bg-opacity-50 text-white text-xs px-1 rounded">
                    {formatFileSize(fileInfo.file_size)}
                  </div>
                )}
              </div>
            ) : (
              <div className="flex items-center space-x-2 p-2 bg-white bg-opacity-10 rounded">
                <Paperclip className="h-4 w-4" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">
                    {fileInfo.original_filename || message.content}
                  </p>
                  {fileInfo.file_size && (
                    <p className="text-xs opacity-75">
                      {formatFileSize(fileInfo.file_size)}
                    </p>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
        
        {/* Text content */}
        {message.message_type === 'text' && (
          <p className="text-sm whitespace-pre-wrap break-words">
            {message.content}
          </p>
        )}
        
        {/* Message metadata */}
        <div className={cn(
          "flex items-center justify-between mt-1 text-xs",
          isOwn ? "text-blue-100" : "text-gray-500"
        )}>
          <span>{formatTime(message.created_at)}</span>
          {isOwn && (
            <span className="ml-2">
              {message.is_read ? "✓✓" : "✓"}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

// Utility functions
function formatFileSize(bytes: number): string {
  const sizes = ['B', 'KB', 'MB', 'GB']
  if (bytes === 0) return '0 B'
  
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return `${Math.round(bytes / Math.pow(1024, i) * 100) / 100} ${sizes[i]}`
}
