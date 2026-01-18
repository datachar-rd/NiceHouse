export function PropertyCardSkeleton() {
  return (
    <div className="property-card rounded-2xl overflow-hidden bg-white ring-1 ring-black/5 shadow-sm animate-pulse">
      {/* Image skeleton */}
      <div className="aspect-[4/3] bg-muted" />
      
      {/* Content skeleton */}
      <div className="p-4 space-y-3">
        {/* Price */}
        <div className="h-8 bg-muted rounded w-2/3" />
        
        {/* Title */}
        <div className="space-y-2">
          <div className="h-5 bg-muted rounded w-full" />
          <div className="h-5 bg-muted rounded w-3/4" />
        </div>
        
        {/* Location */}
        <div className="h-4 bg-muted rounded w-1/2" />
        
        {/* Details */}
        <div className="flex gap-4">
          <div className="h-4 bg-muted rounded w-12" />
          <div className="h-4 bg-muted rounded w-12" />
          <div className="h-4 bg-muted rounded w-16" />
        </div>
        
        {/* Footer */}
        <div className="flex justify-between pt-2 border-t border-border">
          <div className="h-3 bg-muted rounded w-20" />
          <div className="h-3 bg-muted rounded w-16" />
        </div>
      </div>
    </div>
  )
}
