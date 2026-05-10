import { useEffect, useState } from 'react'
import { useT } from '../i18n'

export function ProcessingOverlay() {
  const { t } = useT()
  const [step, setStep] = useState(0)
  const stepKeys = [
    'overlay.step.parse_pdf',
    'overlay.step.parse_xlsx',
    'overlay.step.ocr',
    'overlay.step.cross_ref',
    'overlay.step.build',
  ]

  useEffect(() => {
    const i = setInterval(() => {
      setStep((s) => Math.min(s + 1, stepKeys.length - 1))
    }, 5000)
    return () => clearInterval(i)
  }, [])

  return (
    <div className="fixed inset-0 bg-zinc-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-xl p-8 max-w-sm w-full">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-5 h-5 border-2 border-zinc-900 border-t-transparent rounded-full animate-spin" />
          <p className="font-medium">{t('overlay.title')}</p>
        </div>
        <ul className="text-sm space-y-1.5">
          {stepKeys.map((key, i) => (
            <li
              key={key}
              className={
                i < step ? 'text-emerald-700'
                  : i === step ? 'text-zinc-900 font-medium'
                  : 'text-zinc-300'
              }
            >
              <span className="inline-block w-5">{i < step ? '✓' : i === step ? '⠋' : '○'}</span>
              {t(key)}
            </li>
          ))}
        </ul>
        <p className="text-xs text-zinc-400 mt-4">{t('overlay.hint')}</p>
      </div>
    </div>
  )
}
