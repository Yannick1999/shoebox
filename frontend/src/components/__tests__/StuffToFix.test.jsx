import React from 'react'
import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { StuffToFix } from '../StuffToFix'
import { sampleAnomaly, sampleTransaction } from '../../test/fixtures'
import { renderWithI18n } from '../../test/test-utils'

describe('StuffToFix', () => {
  it('hides outstanding-invoice anomalies (shown elsewhere)', () => {
    const anomalies = [
      sampleAnomaly({ kind: 'outstanding_invoice', references: ['inv_x'] }),
    ]
    const { container } = renderWithI18n(
      <StuffToFix anomalies={anomalies} transactions={[]} onOverride={() => {}} />
    )
    expect(container).toBeEmptyDOMElement()
  })

  it('groups anomalies by kind and shows counts', () => {
    const txn = sampleTransaction()
    const anomalies = [
      sampleAnomaly({ id: 'a1', kind: 'personal_on_business_card', references: [txn.id] }),
      sampleAnomaly({ id: 'a2', kind: 'duplicate_charge', references: [txn.id] }),
      sampleAnomaly({ id: 'a3', kind: 'duplicate_charge', references: [txn.id] }),
    ]
    renderWithI18n(
      <StuffToFix anomalies={anomalies} transactions={[txn]} onOverride={() => {}} />
    )
    // The chip row + the per-group header both render the duplicate count (2).
    expect(screen.getAllByText(/Duplicate charges/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/\(2\)/).length).toBeGreaterThan(0)
  })

  it('calls onOverride with business_expense when "Mark business" is clicked', async () => {
    const txn = sampleTransaction()
    const onOverride = vi.fn()
    const anomalies = [
      sampleAnomaly({
        id: 'a1',
        kind: 'personal_on_business_card',
        references: [txn.id],
      }),
    ]
    renderWithI18n(
      <StuffToFix anomalies={anomalies} transactions={[txn]} onOverride={onOverride} />
    )
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: /mark business/i }))
    expect(onOverride).toHaveBeenCalledWith(txn.id, 'business_expense')
  })

  it('does not show "Mark business" on non-personal anomalies', () => {
    const txn = sampleTransaction()
    const anomalies = [
      sampleAnomaly({ id: 'a1', kind: 'duplicate_charge', references: [txn.id] }),
    ]
    renderWithI18n(
      <StuffToFix anomalies={anomalies} transactions={[txn]} onOverride={() => {}} />
    )
    expect(screen.queryByRole('button', { name: /mark business/i })).toBeNull()
  })
})
