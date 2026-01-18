'use client'

import { useState, useCallback } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '@/providers/auth-provider'
import { useToast } from '@/components/ui/use-toast'
import { togglePropertyFavorite, checkPropertyFavorite } from '@/lib/api/favorites'

export function useFavorite(propertyId: string) {
  const { isAuthenticated, user } = useAuth()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  
  // Check if property is favorited
  const { data: isFavorite = false } = useQuery({
    queryKey: ['favorite', propertyId, user?.id],
    queryFn: () => checkPropertyFavorite(propertyId),
    enabled: isAuthenticated && !!user,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })
  
  // Toggle favorite mutation
  const { mutate: toggleFavorite, isPending: isLoading } = useMutation({
    mutationFn: () => togglePropertyFavorite(propertyId),
    onSuccess: (result) => {
      // Update the favorite status in cache
      queryClient.setQueryData(
        ['favorite', propertyId, user?.id], 
        result.is_favorite
      )
      
      // Invalidate favorites list
      queryClient.invalidateQueries({ 
        queryKey: ['user-favorites', user?.id] 
      })
      
      // Show success message
      toast({
        title: result.is_favorite ? 'Agregado a favoritos' : 'Removido de favoritos',
        description: result.is_favorite 
          ? 'La propiedad se agregó a tu lista de favoritos' 
          : 'La propiedad se removió de tu lista de favoritos',
        variant: 'success'
      })
    },
    onError: (error) => {
      console.error('Error toggling favorite:', error)
      toast({
        title: 'Error',
        description: 'No se pudo actualizar tu lista de favoritos. Intenta de nuevo.',
        variant: 'destructive'
      })
    }
  })
  
  const handleToggle = useCallback(() => {
    if (!isAuthenticated) {
      toast({
        title: 'Inicia sesión',
        description: 'Debes iniciar sesión para guardar propiedades como favoritas.',
        variant: 'warning'
      })
      return
    }
    
    toggleFavorite()
  }, [isAuthenticated, toggleFavorite, toast])
  
  return {
    isFavorite,
    toggleFavorite: handleToggle,
    isLoading
  }
}
