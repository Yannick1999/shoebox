import { useT } from '../i18n'

export function LanguageToggle() {
  const { lang, setLang, t } = useT()
  return (
    <div
      role="group"
      aria-label={t('header.lang.toggle_aria')}
      className="inline-flex items-center text-xs font-medium border border-zinc-200 rounded-md overflow-hidden"
    >
      <button
        onClick={() => setLang('en')}
        aria-pressed={lang === 'en'}
        className={`px-2.5 py-1 transition-colors ${
          lang === 'en'
            ? 'bg-zinc-900 text-white'
            : 'bg-white text-zinc-600 hover:bg-zinc-50'
        }`}
      >
        EN
      </button>
      <button
        onClick={() => setLang('fr')}
        aria-pressed={lang === 'fr'}
        className={`px-2.5 py-1 transition-colors ${
          lang === 'fr'
            ? 'bg-zinc-900 text-white'
            : 'bg-white text-zinc-600 hover:bg-zinc-50'
        }`}
      >
        FR
      </button>
    </div>
  )
}
