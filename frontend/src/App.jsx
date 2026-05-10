import { useEffect, useState } from 'react'
import { api } from './api'
import { I18nProvider, useT } from './i18n'
import { Landing } from './components/Landing'
import { Dashboard } from './components/Dashboard'
import { ConfirmDialog } from './components/ConfirmDialog'

function AppInner() {
  const { t } = useT()
  const [report, setReport] = useState(null)
  const [error, setError] = useState(null)
  const [resetDialogOpen, setResetDialogOpen] = useState(false)

  useEffect(() => {
    api.health()
      .then((h) => {
        if (h.has_report) {
          api.getReport().then(setReport).catch(() => {})
        }
      })
      .catch((err) => setError(err.message))
  }, [])

  const handleLoadDemo = async () => {
    const r = await api.processDemo()
    setReport(r)
  }

  const handleUpload = async (files) => {
    const r = await api.processUpload(files)
    setReport(r)
  }

  const handleOverride = async (txnId, category) => {
    try {
      await api.patchTransaction(txnId, category, true)
      const r = await api.getReport()
      setReport(r)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleUndo = async (txnId, previousCategory) => {
    try {
      await api.patchTransaction(txnId, previousCategory, false)
      const r = await api.getReport()
      setReport(r)
    } catch (err) {
      setError(err.message)
    }
  }

  const requestReset = () => setResetDialogOpen(true)

  const confirmReset = async () => {
    setResetDialogOpen(false)
    try {
      await api.reset()
      setReport(null)
      setError(null)
    } catch (err) {
      setError(err.message)
    }
  }

  if (error && !report) {
    return (
      <div className="min-h-screen flex items-center justify-center p-8">
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-6 text-rose-800 max-w-md">
          <p className="font-medium mb-1">{t('error.backend')}</p>
          <p className="text-sm">{error}</p>
          <p className="text-xs mt-3 text-rose-600">
            {t('error.backend.hint')}{' '}
            <code className="bg-white px-1 py-0.5 rounded">make dev-backend</code>
          </p>
        </div>
      </div>
    )
  }

  if (!report) {
    return <Landing onLoadDemo={handleLoadDemo} onUpload={handleUpload} />
  }

  return (
    <>
      <Dashboard
        report={report}
        onOverride={handleOverride}
        onUndo={handleUndo}
        onReset={requestReset}
      />
      <ConfirmDialog
        open={resetDialogOpen}
        title={t('reset.title')}
        message={t('reset.message')}
        confirmLabel={t('reset.confirm')}
        cancelLabel={t('reset.cancel')}
        tone="danger"
        onConfirm={confirmReset}
        onCancel={() => setResetDialogOpen(false)}
      />
    </>
  )
}

export default function App() {
  return (
    <I18nProvider>
      <AppInner />
    </I18nProvider>
  )
}
