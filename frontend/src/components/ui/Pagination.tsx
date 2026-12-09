import { ChevronLeft, ChevronRight } from 'lucide-react'
import type { PaginationMeta } from '../../types/api'

interface PaginationProps {
  meta: PaginationMeta
  onPageChange: (page: number) => void
}

export function Pagination({ meta, onPageChange }: PaginationProps) {
  if (meta.total_pages <= 1) {
    return (
      <div className="flex items-center justify-between pt-3 text-xs text-zinc-400">
        <span>
          Showing <strong className="text-zinc-200">{meta.total}</strong> record(s)
        </span>
      </div>
    )
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 pt-4 text-xs text-zinc-400">
      <span>
        Page <strong className="text-zinc-200">{meta.page}</strong> of{' '}
        <strong className="text-zinc-200">{meta.total_pages}</strong> ({meta.total} total)
      </span>
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => onPageChange(meta.page - 1)}
          disabled={meta.page <= 1}
          className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-[#0E1014] px-3 py-1.5 font-medium text-zinc-200 hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <ChevronLeft className="h-3.5 w-3.5" />
          Previous
        </button>
        <button
          type="button"
          onClick={() => onPageChange(meta.page + 1)}
          disabled={meta.page >= meta.total_pages}
          className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-[#0E1014] px-3 py-1.5 font-medium text-zinc-200 hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Next
          <ChevronRight className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  )
}
