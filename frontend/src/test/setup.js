import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'
import * as React from 'react'

// Vitest's transform sometimes emits classic-runtime JSX (`React.createElement(...)`)
// instead of the automatic runtime, even when @vitejs/plugin-react is loaded.
// Exposing React on globalThis closes the gap without forcing every source file
// to add `import React from 'react'`.
globalThis.React = React

afterEach(() => {
  cleanup()
})
