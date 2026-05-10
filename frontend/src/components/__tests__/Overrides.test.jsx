import React from 'react'
import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Overrides } from '../Overrides'
import { sampleTransaction } from '../../test/fixtures'
import { renderWithI18n } from '../../test/test-utils'

describe('Overrides', () => {
  it('renders nothing when no transaction is overridden', () => {
    const { container } = renderWithI18n(
      <Overrides transactions={[sampleTransaction()]} onUndo={() => {}} />
    )
    expect(container).toBeEmptyDOMElement()
  })

  it('lists user-overridden transactions with their from→to label', () => {
    const txn = sampleTransaction({
      user_overridden: true,
      category: 'business_expense',
      classification_reasons: ['user override (was personal)'],
    })
    renderWithI18n(<Overrides transactions={[txn]} onUndo={() => {}} />)
    expect(screen.getByText(/PETCO #4521/)).toBeInTheDocument()
    // The from→to text should mention both labels.
    expect(screen.getByText(/personal/i)).toBeInTheDocument()
    expect(screen.getByText(/business/i)).toBeInTheDocument()
  })

  it('calls onUndo with the parsed previous category when Undo is clicked', async () => {
    const txn = sampleTransaction({
      user_overridden: true,
      category: 'business_expense',
      classification_reasons: ['user override (was personal)'],
    })
    const onUndo = vi.fn()
    renderWithI18n(<Overrides transactions={[txn]} onUndo={onUndo} />)
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: /undo/i }))
    expect(onUndo).toHaveBeenCalledWith(txn.id, 'personal')
  })

  it('hides the Undo button when the previous category cannot be parsed', () => {
    const txn = sampleTransaction({
      user_overridden: true,
      category: 'business_expense',
      classification_reasons: ['malformed reason'],
    })
    renderWithI18n(<Overrides transactions={[txn]} onUndo={() => {}} />)
    expect(screen.queryByRole('button', { name: /undo/i })).toBeNull()
  })
})
