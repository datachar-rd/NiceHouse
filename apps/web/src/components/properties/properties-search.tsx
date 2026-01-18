"use client"

import { SearchBar } from '@/components/search/search-bar'

interface PropertiesSearchProps {
  initialParams: {
    q?: string
    location?: string
    type?: string
    transaction?: 'venta' | 'alquiler'
    min_price?: string
    max_price?: string
  }
}

export function PropertiesSearch({ initialParams }: PropertiesSearchProps) {
  return (
    <div className="w-full">
      <SearchBar variant="full" />
    </div>
  )
}
