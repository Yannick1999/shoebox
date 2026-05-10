import React from 'react'
import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { BottomLine } from '../BottomLine'
import { sampleBottomLine } from '../../test/fixtures'
import { renderWithI18n } from '../../test/test-utils'

describe('BottomLine', () => {
  it('renders the headline net profit prominently', () => {
    renderWithI18n(<BottomLine data={sampleBottomLine()} />)
    // Currency formatting may use $ or  $ — match the digits we know are there.
    expect(screen.getByText(/13[\s,]?240\.38|13\s?240,38/)).toBeInTheDocument()
  })

  it('shows revenue and expenses as supporting stats', () => {
    renderWithI18n(<BottomLine data={sampleBottomLine()} />)
    expect(screen.getByText(/14[\s,]?250\.00|14\s?250,00/)).toBeInTheDocument()
    expect(screen.getByText(/1[\s,]?009\.62|1\s?009,62/)).toBeInTheDocument()
  })

  it('renders the four mini-stats (outstanding, on-card, cash, personal)', () => {
    renderWithI18n(<BottomLine data={sampleBottomLine()} />)
    // Outstanding 3,250 and personal 98.80 are visible.
    expect(screen.getByText(/3[\s,]?250\.00|3\s?250,00/)).toBeInTheDocument()
    expect(screen.getByText(/98\.80|98,80/)).toBeInTheDocument()
    expect(screen.getByText(/67\.74|67,74/)).toBeInTheDocument()
  })

  it('handles a negative net profit by switching to a danger tone', () => {
    const { container } = renderWithI18n(
      <BottomLine data={sampleBottomLine({ net_profit: '-500.00' })} />
    )
    // The net profit number should be rendered with the rose-700 class.
    expect(container.querySelector('.text-rose-700')).not.toBeNull()
  })
})
