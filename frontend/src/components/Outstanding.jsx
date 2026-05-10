import { useFormatters, useT } from '../i18n'

export function Outstanding({ invoices, today }) {
  const { t } = useT()
  const { formatMoney, formatDate, daysBetween } = useFormatters()

  if (invoices.length === 0) return null
  const total = invoices.reduce((acc, i) => acc + parseFloat(i.amount), 0).toFixed(2)

  return (
    <section className="bg-white border border-zinc-200 rounded-2xl shadow-sm overflow-hidden">
      <div className="bg-amber-50 border-b border-amber-100 px-6 py-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h2 className="font-semibold text-amber-900 flex items-center gap-2">
          <span>⚠</span> {t('outstanding.title')}
          {today && (
            <span className="text-xs font-normal text-amber-700">
              · {t('outstanding.as_of', { date: formatDate(today) })}
            </span>
          )}
        </h2>
        <p className="text-sm text-amber-800 font-mono tabular-nums">
          {formatMoney(total)} {t('outstanding.suffix')}
        </p>
      </div>

      <ul className="divide-y divide-zinc-100">
        {invoices.map((inv) => {
          const days = today ? daysBetween(inv.date_sent, today) : null
          const overdueClass =
            days == null ? 'text-zinc-500'
              : days > 30 ? 'text-rose-700'
              : days > 14 ? 'text-amber-700'
              : 'text-zinc-500'
          return (
            <li key={inv.id} className="px-6 py-4 flex items-center justify-between gap-4">
              <div className="min-w-0 flex-1">
                <p className="font-medium truncate">{inv.client}</p>
                <p className="text-sm text-zinc-500 truncate">{inv.description}</p>
                <p className="text-xs text-zinc-400 mt-1">
                  {t('outstanding.sent')} {formatDate(inv.date_sent)}
                  {days != null && (
                    <span className={`ml-2 ${overdueClass}`}>
                      · {t('outstanding.days_late', { n: days })}
                    </span>
                  )}
                </p>
              </div>
              <p className="font-mono font-semibold tabular-nums whitespace-nowrap">
                {formatMoney(inv.amount)}
              </p>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
