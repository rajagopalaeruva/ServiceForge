import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import SlaBadge from './SlaBadge';
import type { Job, SlaState } from '../types';

const base: Job = {
  id: 1, technicianId: 1, customerName: 'Acme', status: 'SCHEDULED',
  startTime: '2026-12-18T09:00:00', endTime: '2026-12-18T10:00:00',
};
const withSla = (state: SlaState, priority: Job['priority'] = 'P1', due = '2026-12-18T10:00:00'): Job =>
  ({ ...base, priority, slaState: state, slaDueAt: due });

function badgeText(state: SlaState): string {
  const { container, unmount } = render(<SlaBadge job={withSla(state)} />);
  const text = container.textContent ?? '';
  unmount();
  return text;
}

describe('SlaBadge', () => {
  it('F4_AC_23_ shows the priority text and the state text', () => {
    render(<SlaBadge job={withSla('AT_RISK', 'P2')} />);
    const badge = screen.getByTestId('sla-badge');
    expect(badge.textContent).toContain('P2');
    expect(badge.textContent).toContain('AT_RISK');
  });

  it('F4_AC_23_ shows each priority P1, P2 and P3', () => {
    for (const p of ['P1', 'P2', 'P3'] as const) {
      const { container, unmount } = render(<SlaBadge job={withSla('ON_TRACK', p)} />);
      expect(container.textContent).toContain(p);
      unmount();
    }
  });

  it('F4_AC_24_ the hover text contains the due time as YYYY-MM-DD HH:mm', () => {
    render(<SlaBadge job={withSla('ON_TRACK', 'P1', '2026-12-18T10:00:00')} />);
    expect(screen.getByTestId('sla-badge').getAttribute('title')).toContain('2026-12-18 10:00');
  });

  it('F4_AC_25_ BREACHED, AT_RISK and ON_TRACK differ in visible text', () => {
    const texts = [badgeText('BREACHED'), badgeText('AT_RISK'), badgeText('ON_TRACK')];
    expect(new Set(texts).size).toBe(3);
    expect(texts[0]).toContain('BREACHED');
    expect(texts[1]).toContain('AT_RISK');
    expect(texts[2]).toContain('ON_TRACK');
  });

  it('F4_AC_25_ BREACHED, AT_RISK and ON_TRACK differ in symbol, with the text removed', () => {
    const symbol = (state: SlaState) =>
      badgeText(state).replace('P1', '').replace(state, '').trim();
    const symbols = [symbol('BREACHED'), symbol('AT_RISK'), symbol('ON_TRACK')];
    for (const s of symbols) expect(s.length).toBeGreaterThan(0);
    expect(new Set(symbols).size).toBe(3);
  });

  it('F4_NFR_3_ the badge is readable without colour: it has a symbol and a text', () => {
    for (const state of ['BREACHED', 'AT_RISK', 'ON_TRACK'] as const) {
      const text = badgeText(state);
      expect(text).toContain(state);
      expect(text.replace('P1', '').replace(state, '').trim().length).toBeGreaterThan(0);
    }
  });

  it('F4_AC_23_ an old job without SLA fields renders no badge', () => {
    const { container } = render(<SlaBadge job={base} />);
    expect(screen.queryByTestId('sla-badge')).toBeNull();
    expect(container.textContent).toBe('');
  });
});