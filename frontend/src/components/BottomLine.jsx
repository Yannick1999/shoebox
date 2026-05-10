import { useFormatters, useT } from '../i18n'

export function BottomLine({ data }) {
  const { t } = useT()
  const { formatMoney } = useFormatters()
  const netIsPositive = parseFloat(data.net_profit) > 0
  // expenses_business = card + cash − refunds, so card = business − cash + refunds
  const onCard = (
    parseFloat(data.expenses_business) -
    parseFloat(data.expenses_cash) +
    parseFloat(data.refunds_received)
  ).toFixed(2)

  return (
    <section className="bg-white border border-zinc-200 rounded-2xl p-8 shadow-sm">
      <div className="flex items-baseline justify-between mb-6">
        <h2 className="font-semibold text-zinc-900 flex items-center gap-2">
          <span>📊</span> {t('bottomline.title')}
        </h2>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-8 items-center">
        {/* Net profit hero — left 3 cols */}
        <div className="lg:col-span-3 space-y-2">
          <p className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
            {t('bottomline.net_profit')}
          </p>
          <p className={`text-5xl sm:text-6xl font-mono font-bold tabular-nums leading-none ${
            netIsPositive ? 'text-emerald-700' : 'text-rose-700'
          }`}>
            {formatMoney(data.net_profit)}
          </p>
          <p className="text-sm text-zinc-500">
            {t('bottomline.net_profit.hint')}
          </p>
        </div>

        {/* Revenue + Expenses supports — right 2 cols */}
        <div className="lg:col-span-2 lg:border-l lg:border-zinc-100 lg:pl-8 space-y-5">
          <Stat
            label={t('bottomline.revenue_paid')}
            value={formatMoney(data.revenue_paid)}
            hint={t('bottomline.revenue_paid.hint')}
          />
          <Stat
            label={t('bottomline.expenses_business')}
            value={formatMoney(data.expenses_business)}
            hint={t('bottomline.expenses_business.hint')}
            muted
          />
        </div>
      </div>

      <div className="mt-6 pt-6 border-t border-zinc-100 grid grid-cols-2 sm:grid-cols-4 gap-5 text-sm">
        <Mini
          label={t('bottomline.outstanding')}
          value={formatMoney(data.revenue_outstanding)}
          hint={t('bottomline.outstanding.hint')}
        />
        <Mini
          label={t('bottomline.on_card')}
          value={formatMoney(onCard)}
          hint={t('bottomline.on_card.hint')}
        />
        <Mini
          label={t('bottomline.cash')}
          value={formatMoney(data.expenses_cash)}
          hint={t('bottomline.cash.hint')}
        />
        <Mini
          label={t('bottomline.personal')}
          value={formatMoney(data.expenses_personal_on_card)}
          hint={t('bottomline.personal.hint')}
          tone="warning"
        />
      </div>
    </section>
  )
}

function Stat({ label, value, hint, muted }) {
  return (
    <div>
      <p className="text-xs text-zinc-500 mb-1">{label}</p>
      <p className={`font-mono font-semibold tabular-nums text-2xl ${muted ? 'text-zinc-700' : 'text-zinc-900'}`}>
        {value}
      </p>
      {hint && <p className="text-xs text-zinc-400 mt-1">{hint}</p>}
    </div>
  )
}

function Mini({ label, value, hint, tone }) {
  const toneClass = tone === 'warning' ? 'text-amber-700' : 'text-zinc-700'
  return (
    <div>
      <p className="text-xs font-medium text-zinc-500 mb-0.5">{label}</p>
      <p className={`font-mono font-medium tabular-nums ${toneClass}`}>{value}</p>
      {hint && <p className="text-xs text-zinc-400 mt-0.5 leading-snug">{hint}</p>}
    </div>
  )
}
