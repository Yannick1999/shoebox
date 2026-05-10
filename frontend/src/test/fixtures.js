/** Reusable fixtures for component tests. */

export const sampleTransaction = (overrides = {}) => ({
  id: 'txn_demo123',
  date: '2025-01-23',
  amount: '47.83',
  currency: 'CAD',
  merchant: 'PETCO #4521',
  description: 'Visa TXN TXN-0123-001',
  source: 'visa',
  source_ref: 'visa.pdf:p1:l9',
  payment_method: 'card',
  category: 'personal',
  classification_confidence: 'high',
  classification_reasons: ['notes.txt: petco was for baxter'],
  user_overridden: false,
  flags: [],
  is_business: false,
  is_refund: false,
  ...overrides,
})

export const sampleAnomaly = (overrides = {}) => ({
  id: 'ano_demo1',
  kind: 'personal_on_business_card',
  severity: 'warning',
  title: 'Personal charge on business card',
  message: 'This looks personal.',
  references: ['txn_demo123'],
  suggested_action: 'Reimburse from your personal account.',
  ...overrides,
})

export const sampleBottomLine = (overrides = {}) => ({
  revenue_paid: '14250.00',
  revenue_outstanding: '3250.00',
  expenses_business: '1009.62',
  expenses_personal_on_card: '98.80',
  expenses_cash: '67.74',
  refunds_received: '72.49',
  net_profit: '13240.38',
  ...overrides,
})
