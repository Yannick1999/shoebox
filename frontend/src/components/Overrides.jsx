import { useFormatters, useT } from '../i18n'

/**
 * Parse the previous category out of a classification reason like
 *   "user override (was personal)"
 * Returns null if the format isn't recognized.
 */
function parsePreviousCategory(reasons) {
  if (!reasons || reasons.length === 0) return null
  const reason = reasons[0]
  const match = reason.match(/\(was\s+([a-z_]+)\)/i)
  return match ? match[1] : null
}

export function Overrides({ transactions, onUndo }) {
  const { t } = useT()
  const { formatMoney, formatDate } = useFormatters()

  const overridden = transactions.filter((t) => t.user_overridden)
  if (overridden.length === 0) return null

  return (
    <section className="bg-white border border-zinc-200 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-zinc-100">
        <h2 className="font-semibold text-zinc-900 flex items-center gap-2">
          <span>✎</span> {t('overrides.title')}
          <span className="text-sm font-normal text-zinc-500 ml-1">
            · {t('overrides.subtitle', { n: overridden.length })}
          </span>
        </h2>
      </div>

      <ul className="divide-y divide-zinc-100">
        {overridden.map((txn) => {
          const previousCategory = parsePreviousCategory(txn.classification_reasons)
          const fromLabel = previousCategory
            ? t(`category.${previousCategory}`)
            : '—'
          const toLabel = t(`category.${txn.category}`)

          return (
            <li key={txn.id} className="px-6 py-4 flex items-center justify-between gap-4">
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-zinc-900 truncate">
                  {txn.merchant}
                </p>
                <p className="text-xs text-zinc-500 mt-0.5">
                  {formatDate(txn.date)} · {formatMoney(txn.amount)}
                </p>
                <p className="text-xs text-zinc-400 mt-1 italic">
                  {t('overrides.from_to', { from: fromLabel, to: toLabel })}
                </p>
              </div>
              {previousCategory && (
                <button
                  onClick={() => onUndo(txn.id, previousCategory)}
                  className="text-xs px-3 py-1.5 rounded-md bg-white border border-zinc-200 hover:bg-zinc-100 hover:border-zinc-300 whitespace-nowrap transition-colors flex items-center gap-1"
                >
                  <span>↶</span> {t('overrides.undo')}
                </button>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
