import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import Operations from './Operations'

test('shows the batch upload section', () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  render(<Operations />)
  expect(screen.getByText('Batch prediction')).toBeTruthy()
})
