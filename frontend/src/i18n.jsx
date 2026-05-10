import { createContext, useContext, useEffect, useMemo, useState } from 'react'

/**
 * Tiny i18n layer: messages dictionary + Context + useT() / useFormatters() hooks.
 * No external library — saves ~10KB and avoids a build dep for ~80 strings.
 *
 * Persistence: writes the chosen language to localStorage.
 * Default: navigator.language (fr if any French variant, else en).
 */

const messages = {
  en: {
    'app.title': 'Shoebox',
    'app.tagline': 'Drop your quarterly mess. Get a clean overview.',
    'app.period': 'Quarterly overview',

    'landing.dropzone.title': 'Click to select files, or drop them here',
    'landing.dropzone.subtitle': 'PDF statement · xlsx invoices · txt notes · receipt images',
    'landing.dropzone.dragging': 'Release to upload',
    'landing.upload.no_files': 'No files selected.',
    'landing.upload.bad_files': 'No supported files in selection. Use PDF, xlsx, txt, or images.',
    'landing.or': 'OR',
    'landing.demo': 'Use demo data (Q1 2025)',
    'landing.demo.processing': 'Processing…',
    'landing.demo.hint': 'Demo data is the bundled freelancer shoebox: Visa statement (PDF), invoices (xlsx), notes (txt), and 5 receipt images.',

    'header.reset': 'Reset',
    'header.lang.toggle_aria': 'Switch language',

    'bottomline.title': 'Q1 financial summary',
    'bottomline.revenue_paid': 'Revenue (paid)',
    'bottomline.revenue_paid.hint': 'invoices already collected',
    'bottomline.expenses_business': 'Business expenses',
    'bottomline.expenses_business.hint': 'card + cash receipts − refunds',
    'bottomline.net_profit': 'Net profit',
    'bottomline.net_profit.hint': 'revenue minus business expenses',
    'bottomline.outstanding': 'Owed to you',
    'bottomline.outstanding.hint': 'invoices sent but unpaid',
    'bottomline.on_card': 'Business on card',
    'bottomline.on_card.hint': 'after stripping personal charges',
    'bottomline.cash': 'Cash spent',
    'bottomline.cash.hint': 'paper receipts not on the card',
    'bottomline.personal': 'To reimburse',
    'bottomline.personal.hint': 'personal charges on the business card',

    'outstanding.title': "Money you're owed",
    'outstanding.suffix': 'outstanding',
    'outstanding.as_of': 'as of {date}',
    'outstanding.sent': 'Sent',
    'outstanding.days_late': '{n} days late',

    'stuff.title': 'Stuff to fix',
    'stuff.items_detected_one': '{n} item detected',
    'stuff.items_detected_other': '{n} items detected',
    'stuff.kind.personal_on_business_card': 'Personal charges',
    'stuff.kind.duplicate_charge': 'Duplicate charges',
    'stuff.kind.refund_detected': 'Refunds',
    'stuff.kind.outstanding_invoice': 'Outstanding invoices',
    'stuff.kind.non_receipt_file': 'Non-receipt files',
    'stuff.kind.low_ocr_confidence': 'Hard-to-read receipts',
    'stuff.kind.date_parse_warning': 'Date issues',
    'stuff.kind.subscription_detected': 'Subscriptions',
    'stuff.why': 'why:',
    'stuff.suggested': 'Suggested:',
    'stuff.mark_business': 'Mark business',

    'todos.title': 'Todos from your notes',

    'overrides.title': 'Your overrides',
    'overrides.subtitle': '{n} transaction(s) you have manually re-classified',
    'overrides.from_to': 'was {from} → now {to}',
    'overrides.undo': 'Undo',

    'category.business_expense': 'Business',
    'category.business_income': 'Business income',
    'category.personal': 'Personal',
    'category.refund': 'Refund',
    'category.unclassified': 'Unclassified',

    'dashboard.footer': 'Built from {n} source files · generated {date}',

    'error.backend': "Couldn't reach the backend.",
    'error.backend.hint': 'Make sure the API is running:',

    // Anomaly templates — rendered client-side from structured data so they
    // localize properly. The backend's own English strings remain available
    // for API consumers.
    'anomaly.personal.title': 'Personal charge on business card: {merchant} {amount}',
    'anomaly.personal.message': 'This {date} charge for {amount} at {merchant} looks personal. Reimburse the business account or override the classification if it was actually a business expense.',
    'anomaly.personal.suggested': 'Transfer the amount from your personal account back to the business account.',

    'anomaly.duplicate.title': 'Duplicate charge: {merchant} {amount} ({n}×)',
    'anomaly.duplicate.message': '{n} identical charges from {merchant} on {date} for {amount}. Likely a real double-billing — contact the bank to dispute.',
    'anomaly.duplicate.suggested': 'Open a dispute with the bank for the duplicate.',

    'anomaly.refund_matched.title': 'Refund matched: {merchant} {amount}',
    'anomaly.refund_matched.message': 'Refund of {amount} from {merchant} on {date} matches an original charge of {originalAmount} on {originalDate}.',
    'anomaly.refund_matched.suggested': 'Make sure your accounting reflects this refund.',

    'anomaly.refund_unmatched.title': 'Unmatched refund: {merchant} {amount}',
    'anomaly.refund_unmatched.message': 'Refund of {amount} from {merchant} on {date}. No exact-amount original charge found — likely a partial refund or a plan-change credit (e.g. subscription downgrade).',
    'anomaly.refund_unmatched.suggested': 'Verify with the merchant if needed; record the credit.',

    'anomaly.non_receipt.title': "{filename} doesn't look like a receipt",
    'anomaly.non_receipt.message': 'OCR returned text but no total amount or date could be detected. The file may be a photo, screenshot, or non-receipt image.',
    'anomaly.non_receipt.suggested': 'Move {filename} out of the receipts folder, or replace with the actual receipt.',

    'anomaly.low_ocr.title': '{filename}: OCR was unsure',
    'anomaly.low_ocr.message': 'The image is a receipt, but OCR could not reliably extract the total and/or the date. You can review the image manually and enter the values yourself.',
    'anomaly.low_ocr.suggested': 'Open {filename} in the UI to verify and fill in the missing fields.',

    // Translatable prefixes for classifier reason strings.
    'reason.notes_prefix': 'notes.txt:',
    'reason.vendor_prefix': 'vendor rule:',
    'reason.refund': 'negative amount — refund or reversal',
    'reason.default_cash_receipt': 'default for cash receipts (per notes.txt)',
    'reason.no_rule_matched': 'no rule matched — review manually',
    'reason.user_override': 'user override',

    'overlay.title': 'Processing your shoebox',
    'overlay.step.parse_pdf': 'Parsing Visa statement…',
    'overlay.step.parse_xlsx': 'Reading invoices spreadsheet…',
    'overlay.step.ocr': 'Running OCR on receipts…',
    'overlay.step.cross_ref': 'Cross-referencing with notes…',
    'overlay.step.build': 'Building report…',
    'overlay.hint': 'OCR is the slow part. ~30s total.',

    'reset.title': 'Reset everything?',
    'reset.message': 'This will clear the current report and discard every override you have made. This action cannot be undone.',
    'reset.confirm': 'Reset',
    'reset.cancel': 'Cancel',
  },
  fr: {
    'app.title': 'Shoebox',
    'app.tagline': 'Sortez votre fouillis trimestriel. Obtenez un aperçu clair.',
    'app.period': 'Aperçu trimestriel',

    'landing.dropzone.title': 'Cliquez pour choisir vos fichiers, ou déposez-les ici',
    'landing.dropzone.subtitle': 'relevé PDF · factures xlsx · notes txt · images de reçus',
    'landing.dropzone.dragging': 'Relâchez pour téléverser',
    'landing.upload.no_files': 'Aucun fichier sélectionné.',
    'landing.upload.bad_files': 'Aucun fichier compatible. Utilisez PDF, xlsx, txt ou images.',
    'landing.or': 'OU',
    'landing.demo': 'Utiliser les données de démo (T1 2025)',
    'landing.demo.processing': 'Traitement en cours…',
    'landing.demo.hint': 'Les données de démo sont le shoebox du pigiste : relevé Visa (PDF), factures (xlsx), notes (txt) et 5 images de reçus.',

    'header.reset': 'Réinitialiser',
    'header.lang.toggle_aria': 'Changer de langue',

    'bottomline.title': 'Bilan financier T1',
    'bottomline.revenue_paid': 'Revenus encaissés',
    'bottomline.revenue_paid.hint': 'factures déjà payées par les clients',
    'bottomline.expenses_business': 'Dépenses pro',
    'bottomline.expenses_business.hint': 'carte + reçus comptant − remboursements',
    'bottomline.net_profit': 'Profit net',
    'bottomline.net_profit.hint': 'revenus moins dépenses pro',
    'bottomline.outstanding': 'À encaisser',
    'bottomline.outstanding.hint': 'factures envoyées, pas encore payées',
    'bottomline.on_card': 'Pro sur carte',
    'bottomline.on_card.hint': 'une fois les charges perso retirées',
    'bottomline.cash': 'Comptant payé',
    'bottomline.cash.hint': 'reçus papier hors carte',
    'bottomline.personal': 'À vous rembourser',
    'bottomline.personal.hint': 'charges perso sur la carte pro',

    'outstanding.title': 'Ce qu\'on vous doit',
    'outstanding.suffix': 'à recevoir',
    'outstanding.as_of': 'au {date}',
    'outstanding.sent': 'Envoyée le',
    'outstanding.days_late': '{n} jours de retard',

    'stuff.title': 'À régler',
    'stuff.items_detected_one': '{n} élément détecté',
    'stuff.items_detected_other': '{n} éléments détectés',
    'stuff.kind.personal_on_business_card': 'Charges personnelles',
    'stuff.kind.duplicate_charge': 'Charges dupliquées',
    'stuff.kind.refund_detected': 'Remboursements',
    'stuff.kind.outstanding_invoice': 'Factures impayées',
    'stuff.kind.non_receipt_file': 'Fichiers non-reçus',
    'stuff.kind.low_ocr_confidence': 'Reçus difficiles à lire',
    'stuff.kind.date_parse_warning': 'Problèmes de dates',
    'stuff.kind.subscription_detected': 'Abonnements',
    'stuff.why': 'raison :',
    'stuff.suggested': 'Suggestion :',
    'stuff.mark_business': 'Marquer pro',

    'todos.title': 'Tâches issues de vos notes',

    'overrides.title': 'Vos modifications',
    'overrides.subtitle': '{n} transaction(s) que vous avez reclassée(s) manuellement',
    'overrides.from_to': 'était {from} → maintenant {to}',
    'overrides.undo': 'Annuler',

    'category.business_expense': 'Pro',
    'category.business_income': 'Revenu pro',
    'category.personal': 'Personnel',
    'category.refund': 'Remboursement',
    'category.unclassified': 'Non classifié',

    'dashboard.footer': 'Construit à partir de {n} fichiers source · généré le {date}',

    'error.backend': 'Impossible de joindre le backend.',
    'error.backend.hint': 'Assurez-vous que l\'API est démarrée :',

    'anomaly.personal.title': 'Charge personnelle sur la carte pro : {merchant} {amount}',
    'anomaly.personal.message': 'La transaction du {date} de {amount} chez {merchant} semble personnelle. Remboursez le compte d\'affaires ou changez la classification si c\'est en fait une dépense pro.',
    'anomaly.personal.suggested': 'Transférez le montant de votre compte personnel vers le compte d\'affaires.',

    'anomaly.duplicate.title': 'Charge dupliquée : {merchant} {amount} ({n}×)',
    'anomaly.duplicate.message': '{n} charges identiques de {merchant} le {date} pour {amount}. Probablement une vraie double-facturation — contactez la banque pour contester.',
    'anomaly.duplicate.suggested': 'Ouvrez un litige avec la banque pour la transaction dupliquée.',

    'anomaly.refund_matched.title': 'Remboursement apparié : {merchant} {amount}',
    'anomaly.refund_matched.message': 'Le remboursement de {amount} de {merchant} le {date} correspond à une charge originale de {originalAmount} le {originalDate}.',
    'anomaly.refund_matched.suggested': 'Assurez-vous que votre comptabilité reflète bien ce remboursement.',

    'anomaly.refund_unmatched.title': 'Remboursement sans correspondance : {merchant} {amount}',
    'anomaly.refund_unmatched.message': 'Remboursement de {amount} de {merchant} le {date}. Aucune charge originale au montant exact n\'a été trouvée — probablement un remboursement partiel ou un crédit suite à un changement de forfait.',
    'anomaly.refund_unmatched.suggested': 'Vérifiez avec le marchand au besoin ; enregistrez le crédit.',

    'anomaly.non_receipt.title': '{filename} ne ressemble pas à un reçu',
    'anomaly.non_receipt.message': 'L\'OCR a retourné du texte mais aucun total ni aucune date n\'a pu être détecté. Le fichier est peut-être une photo, une capture d\'écran ou autre chose qu\'un reçu.',
    'anomaly.non_receipt.suggested': 'Sortez {filename} du dossier reçus, ou remplacez-le par le bon reçu.',

    'anomaly.low_ocr.title': '{filename} : l\'OCR n\'était pas sûr',
    'anomaly.low_ocr.message': 'L\'image est bien un reçu, mais l\'OCR n\'a pas pu extraire le total et/ou la date de façon fiable. Vous pouvez examiner l\'image manuellement et saisir les valeurs vous-même.',
    'anomaly.low_ocr.suggested': 'Ouvrez {filename} dans l\'interface pour vérifier et compléter les champs manquants.',

    'reason.notes_prefix': 'notes.txt :',
    'reason.vendor_prefix': 'règle marchand :',
    'reason.refund': 'montant négatif — remboursement ou annulation',
    'reason.default_cash_receipt': 'par défaut pour les reçus comptant (selon notes.txt)',
    'reason.no_rule_matched': 'aucune règle ne correspond — à examiner manuellement',
    'reason.user_override': 'modifié par l\'utilisateur',

    'overlay.title': 'Traitement de votre shoebox',
    'overlay.step.parse_pdf': 'Lecture du relevé Visa…',
    'overlay.step.parse_xlsx': 'Lecture des factures…',
    'overlay.step.ocr': 'OCR des reçus en cours…',
    'overlay.step.cross_ref': 'Croisement avec vos notes…',
    'overlay.step.build': 'Construction du rapport…',
    'overlay.hint': 'L\'OCR prend le plus de temps. ~30s au total.',

    'reset.title': 'Tout réinitialiser ?',
    'reset.message': 'Cela effacera le rapport actuel et toutes les modifications que vous avez faites. Cette action est irréversible.',
    'reset.confirm': 'Réinitialiser',
    'reset.cancel': 'Annuler',
  },
}

/**
 * Demo data is in English (Claude Shannon's notes are written in English).
 * For a real freelancer using their own notes, the language is whatever they
 * wrote in — we don't translate user content. But for the FR demo to look
 * polished, we map the bundled demo todos to a French version.
 */
const DEMO_TODO_FR = {
  "greenloop still hasn't paid invoice 2 — follow up":
    "greenloop n'a toujours pas payé la facture 2 — relancer",
  "atelier nomade invoice still outstanding — they said early may..":
    "facture d'atelier nomade toujours impayée — ils ont dit début mai..",
  "lady from nonna's kitchen mentioned she might need new signage in q2, follow up":
    "la dame de chez nonna's kitchen a mentionné avoir besoin de nouvelle signalisation au T2, relancer",
  "need to figure out if my home office qualifies for a deduction this year":
    "vérifier si mon bureau à domicile est déductible cette année",
  "reminder: renew business registration before june":
    "rappel : renouveler l'enregistrement d'entreprise avant juin",
  "mike from greenloop asked if i do motion graphics — could be a good upsell?":
    "mike de chez greenloop a demandé si je fais du motion design — pourrait être un bon upsell ?",
}

export function translateDemoTodo(text, lang) {
  if (lang !== 'fr') return text
  return DEMO_TODO_FR[text] ?? text
}

/** Translate a classifier reason string by recognizing its prefix. */
export function translateReason(reason, t) {
  if (!reason) return reason
  if (reason.startsWith('notes.txt:')) {
    return `${t('reason.notes_prefix')} ${reason.slice('notes.txt:'.length).trim()}`
  }
  if (reason.startsWith('vendor rule:')) {
    return `${t('reason.vendor_prefix')} ${reason.slice('vendor rule:'.length).trim()}`
  }
  if (reason === 'negative amount — refund or reversal') {
    return t('reason.refund')
  }
  if (reason.startsWith('default for cash receipts')) {
    return t('reason.default_cash_receipt')
  }
  if (reason === 'no rule matched — review manually') {
    return t('reason.no_rule_matched')
  }
  if (reason.startsWith('user override')) {
    return t('reason.user_override')
  }
  return reason
}

const I18nContext = createContext({ lang: 'en', t: (k) => k, setLang: () => {} })

const STORAGE_KEY = 'shoebox.lang'

function detectInitialLang() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'fr' || saved === 'en') return saved
  } catch { /* localStorage may be blocked */ }
  return navigator.language?.toLowerCase().startsWith('fr') ? 'fr' : 'en'
}

export function I18nProvider({ children }) {
  const [lang, setLang] = useState(detectInitialLang)

  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY, lang) } catch { /* ignore */ }
    document.documentElement.lang = lang
  }, [lang])

  const value = useMemo(() => ({
    lang,
    setLang,
    t: (key, params = {}) => {
      let str = messages[lang]?.[key] ?? messages.en[key] ?? key
      for (const [k, v] of Object.entries(params)) {
        str = str.replaceAll(`{${k}}`, v)
      }
      return str
    },
  }), [lang])

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

export function useT() {
  return useContext(I18nContext)
}

/** Hook that returns locale-aware formatters bound to the current language. */
export function useFormatters() {
  const { lang } = useT()
  const locale = lang === 'fr' ? 'fr-CA' : 'en-CA'

  const formatMoney = (value) => {
    const num = typeof value === 'string' ? parseFloat(value) : value
    if (Number.isNaN(num) || num == null) return '—'
    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: 'CAD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num)
  }

  const formatDate = (iso) => {
    if (!iso) return '—'
    const d = new Date(iso.length > 10 ? iso : iso + 'T00:00:00')
    return d.toLocaleDateString(locale, { month: 'short', day: 'numeric', year: 'numeric' })
  }

  const formatDateTime = (iso) => {
    if (!iso) return '—'
    return new Date(iso).toLocaleString(locale, {
      year: 'numeric', month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
    })
  }

  const daysBetween = (a, b) => {
    if (!a || !b) return null
    const da = new Date(a + 'T00:00:00')
    const db = new Date(b + 'T00:00:00')
    return Math.round((db - da) / (1000 * 60 * 60 * 24))
  }

  return { locale, formatMoney, formatDate, formatDateTime, daysBetween }
}
