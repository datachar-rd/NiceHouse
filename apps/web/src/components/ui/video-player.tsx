'use client'

import { useState, useRef, useCallback } from 'react'
import Image from 'next/image'
import { Play, Pause, Volume2, VolumeX, Maximize, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

interface VideoPlayerProps {
  src: string
  poster?: string
  alt?: string
  className?: string
  aspectRatio?: 'video' | 'square' | '4/3'
  autoPlay?: boolean
  muted?: boolean
  loop?: boolean
  showControlsOnHover?: boolean
}

export function VideoPlayer({
  src,
  poster,
  alt = 'Video',
  className,
  aspectRatio = 'video',
  autoPlay = false,
  muted = false,
  loop = false,
  showControlsOnHover = true,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const [isPlaying, setIsPlaying] = useState(autoPlay)
  const [isMuted, setIsMuted] = useState(muted)
  const [isLoading, setIsLoading] = useState(true)
  const [hasError, setHasError] = useState(false)
  const [showControls, setShowControls] = useState(!autoPlay)
  const [showOverlay, setShowOverlay] = useState(!autoPlay)

  const aspectRatioClass = {
    video: 'aspect-video',
    square: 'aspect-square',
    '4/3': 'aspect-[4/3]',
  }[aspectRatio]

  const togglePlay = useCallback(() => {
    if (!videoRef.current) return

    if (isPlaying) {
      videoRef.current.pause()
    } else {
      videoRef.current.play()
      setShowOverlay(false)
    }
    setIsPlaying(!isPlaying)
  }, [isPlaying])

  const toggleMute = useCallback(() => {
    if (!videoRef.current) return
    videoRef.current.muted = !isMuted
    setIsMuted(!isMuted)
  }, [isMuted])

  const toggleFullscreen = useCallback(() => {
    if (!videoRef.current) return
    if (document.fullscreenElement) {
      document.exitFullscreen()
    } else {
      videoRef.current.requestFullscreen()
    }
  }, [])

  const handleLoadedData = () => {
    setIsLoading(false)
  }

  const handleError = () => {
    setIsLoading(false)
    setHasError(true)
  }

  const handleEnded = () => {
    if (!loop) {
      setIsPlaying(false)
      setShowOverlay(true)
    }
  }

  if (hasError) {
    return (
      <div
        className={cn(
          'relative bg-slate-200 dark:bg-slate-800 flex items-center justify-center',
          aspectRatioClass,
          className
        )}
      >
        <div className="text-center text-slate-500 dark:text-slate-400">
          <VolumeX className="w-10 h-10 mx-auto mb-2 opacity-50" />
          <p className="text-sm font-medium">Error al cargar video</p>
        </div>
      </div>
    )
  }

  return (
    <div
      className={cn('relative overflow-hidden bg-black group', aspectRatioClass, className)}
      onMouseEnter={() => showControlsOnHover && setShowControls(true)}
      onMouseLeave={() => showControlsOnHover && !showOverlay && setShowControls(false)}
    >
      {/* Video Element */}
      <video
        ref={videoRef}
        src={src}
        poster={poster}
        className="absolute inset-0 w-full h-full object-cover"
        autoPlay={autoPlay}
        muted={muted}
        loop={loop}
        playsInline
        onLoadedData={handleLoadedData}
        onError={handleError}
        onEnded={handleEnded}
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
      />

      {/* Loading Spinner */}
      {isLoading && (
        <div className="absolute inset-0 flex items-center justify-center bg-black/50">
          <Loader2 className="w-10 h-10 text-white animate-spin" />
        </div>
      )}

      {/* Play Overlay (shown when paused/initial) */}
      {showOverlay && !isLoading && (
        <div
          className="absolute inset-0 flex items-center justify-center bg-black/30 cursor-pointer transition-opacity"
          onClick={togglePlay}
        >
          {poster && (
            <Image
              src={poster}
              alt={alt}
              fill
              className="object-cover"
              sizes="(max-width: 1024px) 100vw, 75vw"
            />
          )}
          <div className="absolute inset-0 bg-black/30" />
          <button
            className="relative z-10 w-20 h-20 rounded-full bg-white/90 dark:bg-black/70 flex items-center justify-center shadow-2xl hover:scale-110 transition-transform"
            aria-label="Play video"
          >
            <Play className="w-8 h-8 text-slate-900 dark:text-white ml-1" fill="currentColor" />
          </button>
        </div>
      )}

      {/* Video Badge */}
      <div className="absolute top-3 left-3 z-10">
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-black/60 text-white text-xs font-medium backdrop-blur-sm">
          <Play className="w-3 h-3" fill="currentColor" />
          Video
        </span>
      </div>

      {/* Controls Bar */}
      {!showOverlay && (
        <div
          className={cn(
            'absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/80 to-transparent transition-opacity duration-300',
            showControls || !showControlsOnHover ? 'opacity-100' : 'opacity-0'
          )}
        >
          <div className="flex items-center gap-3">
            {/* Play/Pause */}
            <button
              onClick={togglePlay}
              className="w-10 h-10 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center transition-colors"
              aria-label={isPlaying ? 'Pause' : 'Play'}
            >
              {isPlaying ? (
                <Pause className="w-5 h-5 text-white" fill="currentColor" />
              ) : (
                <Play className="w-5 h-5 text-white ml-0.5" fill="currentColor" />
              )}
            </button>

            {/* Spacer */}
            <div className="flex-1" />

            {/* Mute/Unmute */}
            <button
              onClick={toggleMute}
              className="w-10 h-10 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center transition-colors"
              aria-label={isMuted ? 'Unmute' : 'Mute'}
            >
              {isMuted ? (
                <VolumeX className="w-5 h-5 text-white" />
              ) : (
                <Volume2 className="w-5 h-5 text-white" />
              )}
            </button>

            {/* Fullscreen */}
            <button
              onClick={toggleFullscreen}
              className="w-10 h-10 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center transition-colors"
              aria-label="Fullscreen"
            >
              <Maximize className="w-5 h-5 text-white" />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

/**
 * Helper function to check if a mime type is a video
 */
export function isVideoMimeType(mimeType?: string | null): boolean {
  return mimeType?.startsWith('video/') ?? false
}

/**
 * Helper function to infer mime type from URL
 */
export function inferMimeType(url: string): string {
  const lowerUrl = url.toLowerCase()
  if (lowerUrl.includes('.mp4')) return 'video/mp4'
  if (lowerUrl.includes('.webm')) return 'video/webm'
  if (lowerUrl.includes('.mov')) return 'video/quicktime'
  if (lowerUrl.includes('.avi')) return 'video/x-msvideo'
  if (lowerUrl.includes('.mkv')) return 'video/x-matroska'
  if (lowerUrl.includes('.png')) return 'image/png'
  if (lowerUrl.includes('.gif')) return 'image/gif'
  if (lowerUrl.includes('.webp')) return 'image/webp'
  return 'image/jpeg' // Default to image
}
