import { API_ENDPOINTS } from '@/lib/constants'
import { authFetch } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

// Helper function to get auth headers
const getAuthHeaders = () => {
  return {
    'Content-Type': 'application/json',
    // 'Authorization': `Bearer ${token}`
  }
}

// Internal: fetch all favorites and map by property_id
async function fetchFavoritesRaw() {
  const res = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.favorites}`, {
    cache: 'no-store',
  })
  if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`)
  const data = await res.json()
  // Backend returns an array; ensure consistent shape
  const list: Array<any> = Array.isArray(data) ? data : data.favorites || []
  return list
}

/**
 * Check if a property is favorited by current user
 */
export async function checkPropertyFavorite(propertyId: string): Promise<boolean> {
  try {
    const favorites = await fetchFavoritesRaw()
    return favorites.some((f) => f.property_id === propertyId || f.property?.id === propertyId)
  } catch (error) {
    console.error('Error checking favorite status:', error)
    return false
  }
}

/**
 * Toggle favorite status for a property
 */
export async function togglePropertyFavorite(propertyId: string): Promise<{ is_favorite: boolean }> {
  try {
    // Determine current state
    const favorites = await fetchFavoritesRaw()
    const existing = favorites.find((f) => f.property_id === propertyId || f.property?.id === propertyId)

    if (existing) {
      // Remove by favorite_id
      const favoriteId = existing.id || existing.favorite_id
      if (!favoriteId) throw new Error('Missing favorite_id for deletion')
      const del = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.favorites}/${favoriteId}`, {
        method: 'DELETE',
      })
      if (!del.ok) throw new Error(`HTTP error! status: ${del.status}`)
      return { is_favorite: false }
    }

    // Add favorite by property_id
    const add = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.favorites}`, {
      method: 'POST',
      body: JSON.stringify({ property_id: propertyId }),
    })
    if (!add.ok) throw new Error(`HTTP error! status: ${add.status}`)
    return { is_favorite: true }
  } catch (error) {
    console.error('Error toggling favorite:', error)
    throw error
  }
}

/**
 * Get all user favorites
 */
export async function getUserFavorites(): Promise<any[]> {
  try {
    return await fetchFavoritesRaw()
  } catch (error) {
    console.error('Error fetching user favorites:', error)
    return []
  }
}

/**
 * Remove property from favorites
 */
export async function removeFromFavorites(propertyId: string): Promise<void> {
  try {
    const favorites = await fetchFavoritesRaw()
    const existing = favorites.find((f) => f.property_id === propertyId || f.property?.id === propertyId)
    const favoriteId = existing?.id || existing?.favorite_id
    if (!favoriteId) return
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.favorites}/${favoriteId}`, {
      method: 'DELETE',
    })
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
  } catch (error) {
    console.error('Error removing from favorites:', error)
    throw error
  }
}
