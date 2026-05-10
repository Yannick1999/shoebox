import { useT } from '../i18n'
import { LanguageToggle } from './LanguageToggle'

export function Header({ period, onReset }) {
  const { t } = useT()
  return (
    <header className="border-b border-zinc-200 bg-white">
      <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-2xl">📂</span>
          <div>
            <h1 className="text-lg font-semibold tracking-tight">{t('app.title')}</h1>
            {period && (
              <p className="text-xs text-zinc-500">
                {t('app.period')} · {period}
              </p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <LanguageToggle />
          {onReset && (
            <button
              onClick={onReset}
              className="text-sm text-zinc-600 hover:text-zinc-900 px-3 py-1.5 rounded-md hover:bg-zinc-100 transition-colors"
            >
              {t('header.reset')}
            </button>
          )}
        </div>
      </div>
    </header>
  )
}
