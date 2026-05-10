import { useEffect, useRef } from 'react'

/**
 * Accessible confirmation dialog.
 *
 * Props:
 *   open           — controls visibility
 *   title          — heading text
 *   message        — body paragraph
 *   confirmLabel   — text for the destructive/primary action
 *   cancelLabel    — text for the cancel action
 *   tone           — "danger" makes the confirm button red, otherwise neutral
 *   onConfirm      — called when user confirms
 *   onCancel       — called when user cancels (Escape, click outside, cancel button)
 */
export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel,
  cancelLabel,
  tone = 'neutral',
  onConfirm,
  onCancel,
}) {
  const cancelButtonRef = useRef(null)

  useEffect(() => {
    if (!open) return
    cancelButtonRef.current?.focus()

    const onKey = (e) => {
      if (e.key === 'Escape') onCancel?.()
      else if (e.key === 'Enter') onConfirm?.()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onCancel, onConfirm])

  if (!open) return null

  const confirmClass = tone === 'danger'
    ? 'bg-rose-600 hover:bg-rose-500 active:bg-rose-700 text-white'
    : 'bg-zinc-900 hover:bg-zinc-800 active:bg-zinc-700 text-white'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-900/40 backdrop-blur-sm animate-[fadeIn_120ms_ease-out]"
      onClick={onCancel}
      role="presentation"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="confirm-dialog-title"
        aria-describedby="confirm-dialog-message"
        className="bg-white rounded-2xl shadow-xl p-6 max-w-sm w-full"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="confirm-dialog-title" className="text-base font-semibold text-zinc-900">
          {title}
        </h2>
        {message && (
          <p id="confirm-dialog-message" className="mt-2 text-sm text-zinc-600">
            {message}
          </p>
        )}
        <div className="mt-6 flex justify-end gap-2">
          <button
            ref={cancelButtonRef}
            onClick={onCancel}
            className="px-4 py-2 text-sm font-medium rounded-md bg-white border border-zinc-200 hover:bg-zinc-50 active:bg-zinc-100 transition-colors"
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${confirmClass}`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
