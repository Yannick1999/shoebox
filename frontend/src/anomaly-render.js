/**
 * Build localized title / message / suggested-action for an anomaly.
 *
 * The backend already populates these fields in English. We re-derive them
 * from the structured data (kind + references) so the UI can show them in
 * the user's language. The English fallback stays available for API consumers.
 */

export function renderAnomaly(anomaly, { transactions, t, formatMoney, formatDate }) {
  const refs = anomaly.references ?? []

  switch (anomaly.kind) {
    case 'personal_on_business_card': {
      const txn = transactions.find((x) => x.id === refs[0])
      if (!txn) return fallback(anomaly)
      const params = {
        merchant: txn.merchant,
        amount: formatMoney(txn.amount),
        date: formatDate(txn.date),
      }
      return {
        title: t('anomaly.personal.title', params),
        message: t('anomaly.personal.message', params),
        suggested: t('anomaly.personal.suggested', params),
      }
    }

    case 'duplicate_charge': {
      const txns = refs.map((id) => transactions.find((x) => x.id === id)).filter(Boolean)
      if (txns.length === 0) return fallback(anomaly)
      const sample = txns[0]
      const params = {
        merchant: sample.merchant,
        amount: formatMoney(sample.amount),
        date: formatDate(sample.date),
        n: txns.length,
      }
      return {
        title: t('anomaly.duplicate.title', params),
        message: t('anomaly.duplicate.message', params),
        suggested: t('anomaly.duplicate.suggested', params),
      }
    }

    case 'refund_detected': {
      const refund = transactions.find((x) => x.id === refs[0])
      const original = refs[1] ? transactions.find((x) => x.id === refs[1]) : null
      if (!refund) return fallback(anomaly)
      const baseParams = {
        merchant: refund.merchant,
        amount: formatMoney(refund.amount),
        date: formatDate(refund.date),
      }
      if (original) {
        const params = {
          ...baseParams,
          originalAmount: formatMoney(original.amount),
          originalDate: formatDate(original.date),
        }
        return {
          title: t('anomaly.refund_matched.title', params),
          message: t('anomaly.refund_matched.message', params),
          suggested: t('anomaly.refund_matched.suggested', params),
        }
      }
      return {
        title: t('anomaly.refund_unmatched.title', baseParams),
        message: t('anomaly.refund_unmatched.message', baseParams),
        suggested: t('anomaly.refund_unmatched.suggested', baseParams),
      }
    }

    case 'non_receipt_file': {
      const filename = baseName(refs[0] ?? '')
      const params = { filename }
      return {
        title: t('anomaly.non_receipt.title', params),
        message: t('anomaly.non_receipt.message', params),
        suggested: t('anomaly.non_receipt.suggested', params),
      }
    }

    case 'low_ocr_confidence': {
      const filename = baseName(refs[0] ?? '')
      const params = { filename }
      return {
        title: t('anomaly.low_ocr.title', params),
        message: t('anomaly.low_ocr.message', params),
        suggested: t('anomaly.low_ocr.suggested', params),
      }
    }

    default:
      return fallback(anomaly)
  }
}

function fallback(anomaly) {
  return {
    title: anomaly.title,
    message: anomaly.message,
    suggested: anomaly.suggested_action,
  }
}

function baseName(path) {
  if (!path) return ''
  const parts = path.split(/[/\\]/)
  return parts[parts.length - 1] || path
}
