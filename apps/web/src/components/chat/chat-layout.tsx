'use client'

import React, { useState, useEffect } from 'react'
import { MessageCircle, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ConversationList } from './conversation-list'
import { ChatInterface } from './chat-interface'
import { useSocket } from '@/hooks/useSocket'
import { cn } from '@/lib/utils'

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
  subject?: string
}

interface ChatLayoutProps {
  className?: string
  initialConversationId?: string
  onClose?: () => void
}

export function ChatLayout({ className, initialConversationId, onClose }: ChatLayoutProps) {
  const [selectedConversation, setSelectedConversation] = useState<Conversation | null>(null)
  const [isMobileView, setIsMobileView] = useState(false)
  const [showConversationList, setShowConversationList] = useState(true)
  const { isConnected, connectionError } = useSocket()

  // Handle responsive layout
  useEffect(() => {
    const checkMobileView = () => {
      setIsMobileView(window.innerWidth < 768)
    }
    
    checkMobileView()
    window.addEventListener('resize', checkMobileView)
    
    return () => window.removeEventListener('resize', checkMobileView)
  }, [])

  // Handle mobile navigation
  useEffect(() => {
    if (isMobileView) {
      setShowConversationList(!selectedConversation)
    } else {
      setShowConversationList(true)
    }
  }, [isMobileView, selectedConversation])

  // Handle conversation selection
  const handleSelectConversation = (conversation: Conversation) => {
    setSelectedConversation(conversation)
    
    if (isMobileView) {
      setShowConversationList(false)
    }
  }

  // Handle back to conversation list (mobile)
  const handleBackToList = () => {
    setSelectedConversation(null)
    setShowConversationList(true)
  }

  return (
    <div className={cn("flex h-full bg-white rounded-lg shadow-sm border", className)}>
      {/* Connection Status */}
      {!isConnected && (
        <div className="absolute top-0 left-0 right-0 bg-yellow-100 border-b border-yellow-200 px-4 py-2 z-10">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <div className="w-2 h-2 bg-yellow-500 rounded-full animate-pulse" />
              <span className="text-sm text-yellow-800">
                {connectionError ? `Error: ${connectionError}` : 'Conectando...'}
              </span>
            </div>
            {connectionError && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => window.location.reload()}
                className="text-yellow-800 hover:text-yellow-900"
              >
                Reintentar
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Conversation List */}
      <div className={cn(
        "flex-shrink-0 w-80 border-r",
        isMobileView && !showConversationList && "hidden",
        isMobileView && showConversationList && "w-full"
      )}>
        <ConversationList
          onSelectConversation={handleSelectConversation}
          selectedConversationId={selectedConversation?.id}
          className="h-full"
        />
      </div>

      {/* Chat Interface */}
      <div className={cn(
        "flex-1 flex flex-col",
        isMobileView && showConversationList && "hidden"
      )}>
        {selectedConversation ? (
          <>
            {/* Mobile Header */}
            {isMobileView && (
              <div className="flex items-center p-4 border-b bg-gray-50">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleBackToList}
                  className="mr-3"
                >
                  ←
                </Button>
                <h3 className="font-semibold text-gray-900">
                  {selectedConversation.other_participant.first_name}{' '}
                  {selectedConversation.other_participant.last_name}
                </h3>
                {onClose && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={onClose}
                    className="ml-auto"
                  >
                    <X className="h-4 w-4" />
                  </Button>
                )}
              </div>
            )}
            
            <ChatInterface
              conversation={selectedConversation}
              onClose={isMobileView ? undefined : onClose}
              className="flex-1"
            />
          </>
        ) : (
          <ChatEmptyState onClose={onClose} />
        )}
      </div>
    </div>
  )
}

interface ChatEmptyStateProps {
  onClose?: () => void
}

function ChatEmptyState({ onClose }: ChatEmptyStateProps) {
  return (
    <div className="flex-1 flex items-center justify-center bg-gray-50">
      <div className="text-center max-w-md mx-auto px-6">
        {onClose && (
          <div className="absolute top-4 right-4">
            <Button variant="ghost" size="sm" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
        )}
        
        <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <MessageCircle className="h-8 w-8 text-blue-600" />
        </div>
        
        <h3 className="text-lg font-semibold text-gray-900 mb-2">
          Selecciona una conversación
        </h3>
        
        <p className="text-gray-600 text-sm mb-6">
          Elige una conversación de la lista para comenzar a chatear con propietarios e inquilinos.
        </p>
        
        <div className="space-y-2 text-xs text-gray-500">
          <p>💬 Chatea en tiempo real</p>
          <p>📷 Comparte imágenes y archivos</p>
          <p>✓ Recibe confirmaciones de lectura</p>
        </div>
      </div>
    </div>
  )
}

// Floating Chat Button Component
interface FloatingChatButtonProps {
  onClick: () => void
  unreadCount?: number
  className?: string
}

export function FloatingChatButton({ onClick, unreadCount = 0, className }: FloatingChatButtonProps) {
  return (
    <Button
      onClick={onClick}
      className={cn(
        "fixed bottom-6 right-6 h-14 w-14 rounded-full shadow-lg hover:shadow-xl transition-all duration-200 z-50",
        "bg-blue-600 hover:bg-blue-700 text-white",
        className
      )}
      size="lg"
    >
      <div className="relative">
        <MessageCircle className="h-6 w-6" />
        {unreadCount > 0 && (
          <div className="absolute -top-2 -right-2 h-5 w-5 bg-red-500 rounded-full flex items-center justify-center">
            <span className="text-xs font-bold text-white">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          </div>
        )}
      </div>
    </Button>
  )
}

// Chat Modal Component
interface ChatModalProps {
  isOpen: boolean
  onClose: () => void
  initialConversationId?: string
  className?: string
}

export function ChatModal({ isOpen, onClose, initialConversationId, className }: ChatModalProps) {
  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div 
        className="absolute inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={onClose}
      />
      
      {/* Modal */}
      <div className={cn(
        "relative w-full max-w-6xl h-full max-h-[90vh] m-4",
        "bg-white rounded-lg shadow-xl overflow-hidden",
        className
      )}>
        <ChatLayout
          onClose={onClose}
          initialConversationId={initialConversationId}
          className="h-full"
        />
      </div>
    </div>
  )
}
