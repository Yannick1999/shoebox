import { useRef, useState } from 'react'
import { useT } from '../i18n'
import { LanguageToggle } from './LanguageToggle'
import { ProcessingOverlay } from './ProcessingOverlay'

const ACCEPTED_EXTENSIONS = /\.(pdf|xlsx|txt|png|jpe?g|tiff?|webp|heic)$/i

function filterAcceptedFiles(files) {
  return files.filter((f) => ACCEPTED_EXTENSIONS.test(f.name))
}

export function Landing({ onLoadDemo, onUpload }) {
  const { t } = useT()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const fileInputRef = useRef(null)

  const runWithLoading = async (fn) => {
    setError(null)
    setLoading(true)
    try {
      await fn()
    } catch (err) {
      setError(err?.message || 'Failed')
    } finally {
      setLoading(false)
    }
  }

  const handleFiles = async (files) => {
    const accepted = filterAcceptedFiles(files)
    if (accepted.length === 0) {
      setError(files.length === 0 ? t('landing.upload.no_files') : t('landing.upload.bad_files'))
      return
    }
    await runWithLoading(() => onUpload(accepted))
  }

  const handleDemo = () => runWithLoading(onLoadDemo)

  const handleClickDropzone = () => {
    if (loading) return
    fileInputRef.current?.click()
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      handleClickDropzone()
    }
  }

  const handleFileInputChange = (e) => {
    const files = Array.from(e.target.files || [])
    handleFiles(files)
    e.target.value = ''  // allow re-selecting the same files later
  }

  const handleDragOver = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!loading) setDragActive(true)
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (loading) return
    const files = Array.from(e.dataTransfer.files || [])
    handleFiles(files)
  }

  return (
    <main className="min-h-screen flex items-center justify-center p-8 bg-zinc-50 relative">
      {loading && <ProcessingOverlay />}

      <div className="absolute top-4 right-4">
        <LanguageToggle />
      </div>

      <div className="max-w-xl w-full bg-white border border-zinc-200 rounded-2xl p-10 shadow-sm">
        <div className="flex items-center gap-3 mb-2">
          <span className="text-3xl">📂</span>
          <h1 className="text-3xl font-semibold tracking-tight">{t('app.title')}</h1>
        </div>
        <p className="text-zinc-600 text-lg">{t('app.tagline')}</p>

        <div
          role="button"
          tabIndex={0}
          aria-label={t('landing.dropzone.title')}
          aria-disabled={loading}
          onClick={handleClickDropzone}
          onKeyDown={handleKeyDown}
          onDragOver={handleDragOver}
          onDragEnter={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={[
            'mt-8 border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors',
            dragActive
              ? 'border-zinc-900 bg-zinc-100'
              : 'border-zinc-300 bg-zinc-50/50 hover:border-zinc-400 hover:bg-zinc-100/60',
            loading && 'pointer-events-none opacity-60',
          ].filter(Boolean).join(' ')}
        >
          <p className="text-sm font-medium text-zinc-700 mb-1">
            {dragActive ? t('landing.dropzone.dragging') : t('landing.dropzone.title')}
          </p>
          <p className="text-xs text-zinc-400">{t('landing.dropzone.subtitle')}</p>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.xlsx,.txt,.png,.jpg,.jpeg,.tif,.tiff,.webp,.heic,image/*"
            onChange={handleFileInputChange}
            className="hidden"
          />
        </div>

        <div className="mt-6 flex items-center gap-3">
          <div className="flex-1 border-t border-zinc-200" />
          <span className="text-xs text-zinc-400 uppercase tracking-wider">
            {t('landing.or')}
          </span>
          <div className="flex-1 border-t border-zinc-200" />
        </div>

        <button
          onClick={handleDemo}
          disabled={loading}
          className="mt-6 w-full bg-zinc-900 text-white font-medium py-3 rounded-xl hover:bg-zinc-800 active:bg-zinc-700 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? t('landing.demo.processing') : t('landing.demo')}
        </button>

        {error && <p className="mt-4 text-sm text-rose-600">⚠ {error}</p>}

        <p className="mt-6 text-xs text-zinc-400">{t('landing.demo.hint')}</p>
      </div>
    </main>
  )
}
