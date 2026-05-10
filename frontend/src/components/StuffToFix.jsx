import { useState } from 'react'
import { translateReason, useFormatters, useT } from '../i18n'
import { renderAnomaly } from '../anomaly-render'

const KIND_META = {
  personal_on_business_card: { icon: '💳', tone: 'amber' },
  duplicate_charge:           { icon: '⊜', tone: 'amber' },
  refund_detected:            { icon: '↩', tone: 'sky' },
  outstanding_invoice:        { icon: '⏰', tone: 'rose' },
  non_receipt_file:           { icon: '🚫', tone: 'zinc' },
  low_ocr_confidence:         { icon: '🔍', tone: 'zinc' },
  date_parse_warning:         { icon: '📅', tone: 'amber' },
  subscription_detected:      { icon: '🔁', tone: 'sky' },
}

const TONE_CLASSES = {
  amber: 'bg-amber-50 text-amber-700 border-amber-200',
  rose: 'bg-rose-50 text-rose-700 border-rose-200',
  sky: 'bg-sky-50 text-sky-700 border-sky-200',
  zinc: 'bg-zinc-100 text-zinc-700 border-zinc-200',
}

export function StuffToFix({ anomalies, transactions, onOverride }) {
  const { t } = useT()
  // Hide outstanding-invoice anomalies (already shown in Outstanding section).
  const filtered = anomalies.filter((a) => a.kind !== 'outstanding_invoice')
  if (filtered.length === 0) return null

  const grouped = {}
  for (const a of filtered) {
    grouped[a.kind] ??= []
    grouped[a.kind].push(a)
  }

  const countLabel = filtered.length === 1
    ? t('stuff.items_detected_one', { n: filtered.length })
    : t('stuff.items_detected_other', { n: filtered.length })

  return (
    <section className="bg-white border border-zinc-200 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-zinc-100">
        <h2 className="font-semibold text-zinc-900 flex items-center gap-2">
          <span>🔧</span> {t('stuff.title')}
          <span className="text-sm font-normal text-zinc-500 ml-1">· {countLabel}</span>
        </h2>
      </div>

      <div className="px-6 py-4 flex flex-wrap gap-2 border-b border-zinc-100">
        {Object.entries(grouped).map(([kind, items]) => {
          const meta = KIND_META[kind] ?? { icon: '·', tone: 'zinc' }
          const label = t(`stuff.kind.${kind}`)
          return (
            <span
              key={kind}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md border text-xs ${TONE_CLASSES[meta.tone]}`}
            >
              <span>{meta.icon}</span>
              {label} ({items.length})
            </span>
          )
        })}
      </div>

      <div className="divide-y divide-zinc-100">
        {Object.entries(grouped).map(([kind, items]) => (
          <Group
            key={kind}
            kind={kind}
            items={items}
            transactions={transactions}
            onOverride={onOverride}
          />
        ))}
      </div>
    </section>
  )
}

function Group({ kind, items, transactions, onOverride }) {
  const { t } = useT()
  const [open, setOpen] = useState(kind === 'personal_on_business_card')
  const meta = KIND_META[kind] ?? { icon: '·', tone: 'zinc' }
  const label = t(`stuff.kind.${kind}`)
  return (
    <div>
      <button
        onClick={() => setOpen(!open)}
        className="w-full px-6 py-3 flex items-center justify-between hover:bg-zinc-50 transition-colors"
      >
        <span className="font-medium text-zinc-800 flex items-center gap-2">
          <span>{meta.icon}</span>
          {label}
          <span className="text-zinc-400 text-sm font-normal">({items.length})</span>
        </span>
        <span className="text-zinc-400 text-sm">{open ? '−' : '+'}</span>
      </button>
      {open && (
        <ul className="px-6 pb-4 space-y-3">
          {items.map((a) => (
            <Item
              key={a.id}
              anomaly={a}
              transactions={transactions}
              onOverride={kind === 'personal_on_business_card' ? onOverride : null}
            />
          ))}
        </ul>
      )}
    </div>
  )
}

function Item({ anomaly, transactions, onOverride }) {
  const { t } = useT()
  const { formatMoney, formatDate } = useFormatters()
  const txn = anomaly.references?.[0]
    ? transactions.find((x) => x.id === anomaly.references[0])
    : null

  const rendered = renderAnomaly(anomaly, { transactions, t, formatMoney, formatDate })

  return (
    <li className="bg-zinc-50/50 border border-zinc-100 rounded-lg p-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-zinc-900">{rendered.title}</p>
          <p className="text-xs text-zinc-600 mt-1">{rendered.message}</p>
          {txn?.classification_reasons?.length > 0 && (
            <p className="text-xs text-zinc-400 mt-1 italic">
              {t('stuff.why')} {translateReason(txn.classification_reasons[0], t)}
            </p>
          )}
          {rendered.suggested && (
            <p className="text-xs text-zinc-500 mt-2">
              <span className="font-medium">{t('stuff.suggested')}</span>{' '}
              {rendered.suggested}
            </p>
          )}
        </div>
        {onOverride && txn && (
          <button
            onClick={() => onOverride(txn.id, 'business_expense')}
            className="text-xs px-3 py-1.5 rounded-md bg-white border border-zinc-200 hover:bg-zinc-100 hover:border-zinc-300 whitespace-nowrap transition-colors"
          >
            {t('stuff.mark_business')}
          </button>
        )}
      </div>
    </li>
  )
}
