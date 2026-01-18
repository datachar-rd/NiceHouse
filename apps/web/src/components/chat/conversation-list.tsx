'use client'

import React, { useState, useEffect, useCallback } from 'react'
import { Search, MessageCircle, Archive, MoreHorizontal } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Avatar } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { 
  DropdownMenu, 
  DropdownMenuContent, 
  DropdownMenuItem, 
  DropdownMenuTrigger 
} from '@/components/ui/dropdown-menu'
import { useAuth } from '@/providers/auth-provider'
import { useToast } from '@/components/ui/use-toast'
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

interface ConversationListProps {
  onSelectConversation: (conversation: Conversation) => void
  selectedConversationId?: string
  className?: string
}

export function ConversationList({ 
  onSelectConversation, 
  selectedConversationId, 
  className 
}: ConversationListProps) {
  const { user, getValidToken } = useAuth()
  const { toast } = useToast()
  const { isConnected, on, off } = useSocket()
  
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [showArchived, setShowArchived] = useState(false)

  // Load conversations
  const loadConversations = useCallback(async () => {
    try {
      setIsLoading(true)
      const token = await getValidToken()
      
      const response = await fetch(
        `/api/v1/chat/conversations?limit=50${showArchived ? '&status_filter=archived' : ''}`,
        {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      )
      
      if (response.ok) {
        const data = await response.json()
        setConversations(data.conversations || [])
      } else {
        toast({
          title: "Error",
          description: "Failed to load conversations",
          variant: "destructive"
        })
      }
    } catch (error) {
      console.error('Failed to load conversations:', error)
      toast({
        title: "Error",
        description: "Failed to load conversations",
        variant: "destructive"
      })
    } finally {
      setIsLoading(false)
    }
  }, [getValidToken, showArchived, toast])

  // Archive conversation
  const archiveConversation = useCallback(async (conversationId: string) => {
    try {
      const token = await getValidToken()
      
      const response = await fetch(
        `/api/v1/chat/conversations/${conversationId}/archive`,
        {
          method: 'PATCH',
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      )
      
      if (response.ok) {
        // Remove from current list
        setConversations(prev => 
          prev.filter(conv => conv.id !== conversationId)
        )
        
        toast({
          title: "Success",
          description: "Conversation archived"
        })
      } else {
        toast({
          title: "Error",
          description: "Failed to archive conversation",
          variant: "destructive"
        })
      }
    } catch (error) {
      console.error('Failed to archive conversation:', error)
      toast({
        title: "Error",
        description: "Failed to archive conversation",
        variant: "destructive"
      })
    }
  }, [getValidToken, toast])

  // Block conversation
  const blockConversation = useCallback(async (conversationId: string) => {
    try {
      const token = await getValidToken()
      
      const response = await fetch(
        `/api/v1/chat/conversations/${conversationId}/block`,
        {
          method: 'PATCH',
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      )
      
      if (response.ok) {
        // Update conversation status
        setConversations(prev => 
          prev.map(conv => 
            conv.id === conversationId 
              ? { ...conv, status: 'blocked' as const }
              : conv
          )
        )
        
        toast({
          title: "Success",
          description: "Conversation blocked"
        })
      } else {
        toast({
          title: "Error",
          description: "Failed to block conversation",
          variant: "destructive"
        })
      }
    } catch (error) {
      console.error('Failed to block conversation:', error)
      toast({
        title: "Error",
        description: "Failed to block conversation",
        variant: "destructive"
      })
    }
  }, [getValidToken, toast])

  // Socket event handlers
  useEffect(() => {
    if (!isConnected) return

    const handleNewMessage = (message: any) => {
      // Update conversation with new message
      setConversations(prev => 
        prev.map(conv => {
          if (conv.id === message.conversation_id) {
            return {
              ...conv,
              last_message_at: message.created_at,
              unread_count: message.sender_id !== user?.id 
                ? conv.unread_count + 1 
                : conv.unread_count
            }
          }
          return conv
        })
      )
    }

    const handleMessagesRead = (data: { conversation_id: string; reader_id: string }) => {
      if (data.reader_id === user?.id) {
        // Reset unread count for this conversation
        setConversations(prev => 
          prev.map(conv => 
            conv.id === data.conversation_id 
              ? { ...conv, unread_count: 0 }
              : conv
          )
        )
      }
    }

    const handleConversationBlocked = (data: { conversation_id: string; blocked_by: string }) => {
      setConversations(prev => 
        prev.map(conv => 
          conv.id === data.conversation_id 
            ? { ...conv, status: 'blocked' as const }
            : conv
        )
      )
    }

    on('new_message', handleNewMessage)
    on('messages_read', handleMessagesRead)
    on('conversation_blocked', handleConversationBlocked)

    return () => {
      off('new_message', handleNewMessage)
      off('messages_read', handleMessagesRead)
      off('conversation_blocked', handleConversationBlocked)
    }
  }, [isConnected, user?.id, on, off])

  // Load conversations on mount and when filter changes
  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  // Filter conversations based on search
  const filteredConversations = conversations.filter(conv => {
    if (!searchQuery) return true
    
    const query = searchQuery.toLowerCase()
    const otherParticipant = conv.other_participant
    const participantName = `${otherParticipant.first_name} ${otherParticipant.last_name}`.toLowerCase()
    const propertyTitle = conv.property.title.toLowerCase()
    
    return participantName.includes(query) || propertyTitle.includes(query)
  })

  // Format last message time
  const formatLastMessageTime = (timestamp?: string) => {
    if (!timestamp) return ''
    
    const date = new Date(timestamp)
    const now = new Date()
    const diffInHours = (now.getTime() - date.getTime()) / (1000 * 60 * 60)
    
    if (diffInHours < 1) {
      return 'Ahora'
    } else if (diffInHours < 24) {
      return `${Math.floor(diffInHours)}h`
    } else if (diffInHours < 24 * 7) {
      return `${Math.floor(diffInHours / 24)}d`
    } else {
      return date.toLocaleDateString('es-DO', { 
        month: 'short', 
        day: 'numeric' 
      })
    }
  }

  return (
    <div className={cn("flex flex-col h-full bg-white border-r", className)}>
      {/* Header */}
      <div className="p-4 border-b">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">
            Mensajes
          </h2>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setShowArchived(!showArchived)}
            className={cn(
              "text-sm",
              showArchived && "bg-gray-100"
            )}
          >
            <Archive className="h-4 w-4 mr-1" />
            {showArchived ? "Activos" : "Archivados"}
          </Button>
        </div>
        
        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            placeholder="Buscar conversaciones..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto">
        {isLoading ? (
          <div className="flex justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
          </div>
        ) : filteredConversations.length === 0 ? (
          <div className="text-center py-8 px-4">
            <MessageCircle className="h-12 w-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500">
              {searchQuery 
                ? "No se encontraron conversaciones" 
                : showArchived 
                  ? "No hay conversaciones archivadas"
                  : "No hay conversaciones aún"
              }
            </p>
            {!searchQuery && !showArchived && (
              <p className="text-sm text-gray-400 mt-1">
                Las conversaciones aparecerán cuando contactes propietarios
              </p>
            )}
          </div>
        ) : (
          <div className="divide-y">
            {filteredConversations.map((conversation) => (
              <ConversationItem
                key={conversation.id}
                conversation={conversation}
                isSelected={conversation.id === selectedConversationId}
                onSelect={() => onSelectConversation(conversation)}
                onArchive={() => archiveConversation(conversation.id)}
                onBlock={() => blockConversation(conversation.id)}
                formatTime={formatLastMessageTime}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

interface ConversationItemProps {
  conversation: Conversation
  isSelected: boolean
  onSelect: () => void
  onArchive: () => void
  onBlock: () => void
  formatTime: (timestamp?: string) => string
}

function ConversationItem({ 
  conversation, 
  isSelected, 
  onSelect, 
  onArchive, 
  onBlock, 
  formatTime 
}: ConversationItemProps) {
  const otherParticipant = conversation.other_participant
  const hasUnread = conversation.unread_count > 0
  
  return (
    <div
      className={cn(
        "flex items-center p-4 hover:bg-gray-50 cursor-pointer transition-colors",
        isSelected && "bg-blue-50 border-r-2 border-blue-600",
        conversation.status === 'blocked' && "opacity-60"
      )}
      onClick={onSelect}
    >
      {/* Avatar */}
      <div className="relative">
        <Avatar className="h-12 w-12">
          <img 
            src={otherParticipant.profile_image_url || `/api/avatar/${otherParticipant.id}`} 
            alt={`${otherParticipant.first_name} ${otherParticipant.last_name}`}
            className="h-full w-full object-cover"
          />
        </Avatar>
        {otherParticipant.is_online && (
          <div className="absolute bottom-0 right-0 h-3 w-3 bg-green-500 border-2 border-white rounded-full" />
        )}
      </div>

      {/* Content */}
      <div className="flex-1 ml-3 min-w-0">
        <div className="flex items-center justify-between">
          <h3 className={cn(
            "text-sm font-medium text-gray-900 truncate",
            hasUnread && "font-semibold"
          )}>
            {otherParticipant.first_name} {otherParticipant.last_name}
          </h3>
          <div className="flex items-center space-x-2">
            {hasUnread && (
              <Badge variant="default" className="text-xs min-w-[20px] h-5 flex items-center justify-center">
                {conversation.unread_count > 99 ? '99+' : conversation.unread_count}
              </Badge>
            )}
            <span className="text-xs text-gray-500">
              {formatTime(conversation.last_message_at)}
            </span>
          </div>
        </div>
        
        <p className="text-sm text-gray-600 truncate mt-1">
          {conversation.property.title}
        </p>
        
        {conversation.property.address_city && (
          <p className="text-xs text-gray-500 truncate">
            {conversation.property.address_city}
            {conversation.property.price && (
              <span className="ml-2">• DOP ${conversation.property.price.toLocaleString()}</span>
            )}
          </p>
        )}
        
        {conversation.status === 'blocked' && (
          <Badge variant="destructive" className="text-xs mt-1">
            Bloqueado
          </Badge>
        )}
      </div>

      {/* Actions */}
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="ghost"
            size="sm"
            className="ml-2 opacity-0 group-hover:opacity-100 transition-opacity"
            onClick={(e) => e.stopPropagation()}
          >
            <MoreHorizontal className="h-4 w-4" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem onClick={(e) => {
            e.stopPropagation()
            onArchive()
          }}>
            <Archive className="h-4 w-4 mr-2" />
            Archivar
          </DropdownMenuItem>
          {conversation.status !== 'blocked' && (
            <DropdownMenuItem 
              onClick={(e) => {
                e.stopPropagation()
                onBlock()
              }}
              className="text-red-600"
            >
              Bloquear
            </DropdownMenuItem>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  )
}
