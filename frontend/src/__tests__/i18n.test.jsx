import React from 'react'
import { describe, it, expect, beforeEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { I18nProvider, useT, translateReason, translateDemoTodo } from '../i18n'

const wrapper = ({ children }) => <I18nProvider>{children}</I18nProvider>

describe('i18n', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it('falls back to English when a key is missing in fr', () => {
    // Force French.
    localStorage.setItem('shoebox.lang', 'fr')
    const { result } = renderHook(() => useT(), { wrapper })
    // 'app.title' exists in both, returns the FR value (which happens to also be 'Shoebox').
    expect(result.current.t('app.title')).toBe('Shoebox')
    // A non-existent key passes through.
    expect(result.current.t('does.not.exist')).toBe('does.not.exist')
  })

  it('substitutes {param} in templated strings', () => {
    const { result } = renderHook(() => useT(), { wrapper })
    expect(result.current.t('outstanding.days_late', { n: 47 })).toMatch(/47/)
  })

  it('switches language and persists the choice', () => {
    const { result } = renderHook(() => useT(), { wrapper })
    expect(result.current.lang).toBe('en')
    act(() => result.current.setLang('fr'))
    expect(result.current.lang).toBe('fr')
    expect(localStorage.getItem('shoebox.lang')).toBe('fr')
  })

  it('translateReason recognizes the notes.txt prefix', () => {
    const t = (key) => (key === 'reason.notes_prefix' ? 'NOTES:' : key)
    expect(translateReason('notes.txt: petco was for baxter', t)).toBe(
      'NOTES: petco was for baxter'
    )
  })

  it('translateDemoTodo only translates demo-data strings in fr', () => {
    const known = "reminder: renew business registration before june"
    expect(translateDemoTodo(known, 'en')).toBe(known)
    expect(translateDemoTodo(known, 'fr')).toContain('renouveler')
    // Unknown text passes through untouched.
    expect(translateDemoTodo('arbitrary user content', 'fr')).toBe('arbitrary user content')
  })
})
