import React from 'react'
import { render } from '@testing-library/react'
import { I18nProvider } from '../i18n'

/** Render a component wrapped in the i18n provider so useT() works. */
export function renderWithI18n(ui, options = {}) {
  return render(<I18nProvider>{ui}</I18nProvider>, options)
}
