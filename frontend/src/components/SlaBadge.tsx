import { formatDue } from '../lib/jobs';
import type { Job, SlaState } from '../types';

/** Text and symbol per state, so the badge reads without colour (NFR-3). Display only, no rule. */
const SYMBOLS: Record<SlaState, string> = {
  BREACHED: '\u2716',
  AT_RISK: '\u26A0',
  ON_TRACK: '\u2714',
  MET: '\u2713',
  NOT_APPLICABLE: '\u2013',
};

export default function SlaBadge({ job }: { job: Job }) {
  if (!job.priority && !job.slaState) return null;
  const state = job.slaState ?? undefined;
  const symbol = state ? SYMBOLS[state] ?? '' : '';
  const due = formatDue(job.slaDueAt);
  return (
    <span className={'sla-badge sla-' + (state ?? 'none').toLowerCase()}
          title={due || undefined} data-testid="sla-badge">
      <span aria-hidden="true">{symbol}</span>{' '}
      {[job.priority, state].filter(Boolean).join(' ')}
    </span>
  );
}
