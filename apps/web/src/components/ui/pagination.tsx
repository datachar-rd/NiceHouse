import * as React from 'react'
import { ChevronLeft, ChevronRight, ChevronsRight, MoreHorizontal } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'

interface PaginationProps {
  currentPage: number
  totalPages: number
  onPageChange: (page: number) => void
  hasNext: boolean
  hasPrev: boolean
  maxVisible?: number
  /** Hide last page number if totalPages exceeds this threshold */
  hideLastPageThreshold?: number
}

export function Pagination({
  currentPage,
  totalPages,
  onPageChange,
  hasNext,
  hasPrev,
  maxVisible = 5,
  hideLastPageThreshold = 99
}: PaginationProps) {
  // Don't show the actual last page number if it's too large
  const showLastPageNumber = totalPages <= hideLastPageThreshold
  // Calculate which page numbers to show
  const getVisiblePages = () => {
    if (totalPages <= maxVisible) {
      return Array.from({ length: totalPages }, (_, i) => i + 1)
    }

    const halfVisible = Math.floor(maxVisible / 2)
    let start = currentPage - halfVisible
    let end = currentPage + halfVisible

    if (start < 1) {
      start = 1
      end = maxVisible
    }

    if (end > totalPages) {
      end = totalPages
      start = totalPages - maxVisible + 1
    }

    return Array.from({ length: end - start + 1 }, (_, i) => start + i)
  }

  const visiblePages = getVisiblePages()
  const showStartEllipsis = visiblePages[0] > 2
  const showEndEllipsis = visiblePages[visiblePages.length - 1] < totalPages - 1

  return (
    <nav className="flex items-center justify-center space-x-1" aria-label="Paginación">
      {/* Previous Button */}
      <Button
        variant="outline"
        size="sm"
        onClick={() => onPageChange(currentPage - 1)}
        disabled={!hasPrev}
        className="h-9 w-9 p-0"
        aria-label="Página anterior"
      >
        <ChevronLeft className="h-4 w-4" />
      </Button>

      {/* First page */}
      {visiblePages[0] > 1 && (
        <Button
          variant={currentPage === 1 ? 'default' : 'outline'}
          size="sm"
          onClick={() => onPageChange(1)}
          className="h-9 w-9 p-0"
        >
          1
        </Button>
      )}

      {/* Start ellipsis */}
      {showStartEllipsis && (
        <span className="flex h-9 w-9 items-center justify-center text-sm text-muted-foreground">
          <MoreHorizontal className="h-4 w-4" />
        </span>
      )}

      {/* Visible pages */}
      {visiblePages.map((page) => (
        <Button
          key={page}
          variant={currentPage === page ? 'default' : 'outline'}
          size="sm"
          onClick={() => onPageChange(page)}
          className="h-9 w-9 p-0"
          aria-current={currentPage === page ? 'page' : undefined}
        >
          {page}
        </Button>
      ))}

      {/* End ellipsis */}
      {showEndEllipsis && (
        <span className="flex h-9 w-9 items-center justify-center text-sm text-muted-foreground">
          <MoreHorizontal className="h-4 w-4" />
        </span>
      )}

      {/* Last page - only show number if within threshold */}
      {visiblePages[visiblePages.length - 1] < totalPages && showLastPageNumber && (
        <Button
          variant={currentPage === totalPages ? 'default' : 'outline'}
          size="sm"
          onClick={() => onPageChange(totalPages)}
          className="h-9 w-9 p-0"
        >
          {totalPages}
        </Button>
      )}

      {/* Go to last page button (when page number is hidden) */}
      {visiblePages[visiblePages.length - 1] < totalPages && !showLastPageNumber && (
        <Button
          variant="outline"
          size="sm"
          onClick={() => onPageChange(totalPages)}
          className="h-9 w-9 p-0"
          aria-label="Ir a la última página"
          title={`Ir a página ${totalPages}`}
        >
          <ChevronsRight className="h-4 w-4" />
        </Button>
      )}

      {/* Next Button */}
      <Button
        variant="outline"
        size="sm"
        onClick={() => onPageChange(currentPage + 1)}
        disabled={!hasNext}
        className="h-9 w-9 p-0"
        aria-label="Página siguiente"
      >
        <ChevronRight className="h-4 w-4" />
      </Button>
    </nav>
  )
}

// Info component to show pagination details
interface PaginationInfoProps {
  currentPage: number
  totalPages: number
  totalItems: number
  itemsPerPage: number
  className?: string
}

export function PaginationInfo({
  currentPage,
  totalPages,
  totalItems,
  itemsPerPage,
  className
}: PaginationInfoProps) {
  const startItem = (currentPage - 1) * itemsPerPage + 1
  const endItem = Math.min(currentPage * itemsPerPage, totalItems)

  return (
    <div className={cn('text-sm text-muted-foreground', className)}>
      Mostrando {startItem}-{endItem} de {totalItems} resultados
    </div>
  )
}
