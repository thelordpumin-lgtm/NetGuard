import { AlertTriangle } from 'lucide-react'
import { Modal } from './Modal'

interface ConfirmDialogProps {
  open: boolean
  title: string
  description: string
  confirmLabel?: string
  cancelLabel?: string
  variant?: 'danger' | 'warning' | 'primary'
  loading?: boolean
  onConfirm: () => void
  onCancel: () => void
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'danger',
  loading = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const buttonStyles: Record<NonNullable<ConfirmDialogProps['variant']>, string> = {
    danger: 'bg-rose-600 hover:bg-rose-500 focus:ring-rose-400 text-white',
    warning: 'bg-amber-500 hover:bg-amber-400 focus:ring-amber-300 text-[#060709]',
    primary: 'bg-[#8CEB34] hover:bg-[#9EF24B] focus:ring-[#8CEB34] text-[#060709]',
  }

  return (
    <Modal open={open} title={title} onClose={onCancel} maxWidthClass="max-w-md">
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-amber-500/15 text-amber-400">
          <AlertTriangle className="h-5 w-5" />
        </div>
        <p className="text-sm leading-relaxed text-zinc-300">{description}</p>
      </div>
      <div className="mt-6 flex items-center justify-end gap-3">
        <button
          type="button"
          onClick={onCancel}
          disabled={loading}
          className="rounded-full border border-white/15 bg-[#0E1014] px-4 py-2 text-xs font-semibold text-zinc-200 hover:bg-white/10 disabled:opacity-50"
        >
          {cancelLabel}
        </button>
        <button
          type="button"
          onClick={onConfirm}
          disabled={loading}
          className={`rounded-full px-4 py-2 text-xs font-semibold focus:outline-none focus:ring-2 disabled:opacity-50 ${buttonStyles[variant]}`}
        >
          {loading ? 'Processing...' : confirmLabel}
        </button>
      </div>
    </Modal>
  )
}
