import React from 'react';
import { render, act } from '@testing-library/react';
import { vi, expect, it } from 'vitest';
import { FinTwinProvider, useFinTwin } from './FinTwinContext';
import { STORAGE_KEYS } from '../lib/format';
vi.mock('../api', () => ({
  healthCheck: async () => ({ status: 'offline' }),
  fetchConversationsAPI: async () => [],
}));
it('drops ledger and chat on identity change even when the backend is offline', () => {
  localStorage.clear();
  localStorage.setItem(STORAGE_KEYS.months, JSON.stringify([{month:'2024-01'}]));
  let state;
  function Probe() { state=useFinTwin(); return null; }
  const view=render(<FinTwinProvider><Probe /></FinTwinProvider>);
  act(() => state.setUser({email:'a@example.org'}));
  expect(state.months).toEqual([]);
  act(() => {state.setMonths([{month:'2026-01'}]); state.setChat([{text:'private'}]);});
  expect(state.months).toHaveLength(1);
  expect(state.chat).toHaveLength(1);
  act(() => state.setUser({email:'b@example.org'}));
  expect(state.months).toEqual([]);
  expect(state.chat).toEqual([]);
  act(() => state.handleQuickDemo());
  expect(state.months.length).toBeGreaterThan(0);
  act(() => state.handleLogout());
  expect(state.months).toEqual([]);
  view.unmount();
});
