import { useFormatters, useT } from '../i18n'
import { Header } from './Header'
import { BottomLine } from './BottomLine'
import { Outstanding } from './Outstanding'
import { StuffToFix } from './StuffToFix'
import { Todos } from './Todos'
import { Overrides } from './Overrides'

export function Dashboard({ report, onOverride, onUndo, onReset }) {
  const { t } = useT()
  const { formatDateTime } = useFormatters()
  const today = report.today  // as-of date for lateness calc (set by backend; demo path pins it to 2025-04-30)

  return (
    <div className="min-h-screen bg-zinc-50">
      <Header period={report.period} onReset={onReset} />
      <main className="max-w-5xl mx-auto px-6 py-8 space-y-6">
        <BottomLine data={report.bottom_line} />
        <Outstanding invoices={report.outstanding_invoices} today={today} />
        <StuffToFix
          anomalies={report.anomalies}
          transactions={report.transactions}
          onOverride={onOverride}
        />
        <Overrides transactions={report.transactions} onUndo={onUndo} />
        <Todos todos={report.todos} />
        <p className="text-center text-xs text-zinc-400 py-4">
          {t('dashboard.footer', {
            n: report.sources.length,
            date: formatDateTime(report.generated_at),
          })}
        </p>
      </main>
    </div>
  )
}
