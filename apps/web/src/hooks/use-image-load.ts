"use client"

import { useState, useCallback } from 'react'

export function useImageLoad() {
  const [isLoaded, setIsLoaded] = useState(false)
  const [hasError, setHasError] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  const onLoad = useCallback(() => {
    setIsLoaded(true)
    setIsLoading(false)
    setHasError(false)
  }, [])

  const onError = useCallback(() => {
    setIsLoaded(false)
    setIsLoading(false)
    setHasError(true)
  }, [])

  const reset = useCallback(() => {
    setIsLoaded(false)
    setIsLoading(true)
    setHasError(false)
  }, [])

  return { isLoaded, hasError, isLoading, onLoad, onError, reset }
}

