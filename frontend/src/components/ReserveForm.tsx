import type { FormEvent } from 'react';
import { jobLabel } from '../lib/jobs';
import type { Job, Part, ReservationFormLine } from '../types';

interface Props {
  job: Job;
  parts: Part[];
  lines: ReservationFormLine[];
  confirming: boolean;
  partName: (partId: number | null) => string;
  onChangeLine: (index: number, change: Partial<ReservationFormLine>) => void;
  onAddLine: () => void;
  onRemoveLine: (index: number) => void;
  onSubmit: () => void;
  onBack: () => void;
  onCancel: () => void;
}

export default function ReserveForm(p: Props) {
  const submit = (e: FormEvent) => {
    e.preventDefault();
    p.onSubmit();
  };

  return (
    <form className="reserve-form" onSubmit={submit}>
      <fieldset>
        <legend>Reserve parts for job {jobLabel(p.job)}</legend>
        {!p.confirming && (
          <>
            {p.lines.map((line, i) => (
              <div className="reserve-line" key={i}>
                <label htmlFor={`reserve-part-${i}`}>{`Part (line ${i + 1})`}</label>
                <select
                  id={`reserve-part-${i}`}
                  name={`reservePart${i}`}
                  value={line.partId === null ? '' : String(line.partId)}
                  onChange={e => p.onChangeLine(i, { partId: e.target.value === '' ? null : Number(e.target.value) })}
                >
                  <option value="">Choose a part</option>
                  {p.parts.map(part => (
                    <option key={part.id} value={String(part.id)}>{`${part.name} (${part.available} available)`}</option>
                  ))}
                </select>
                <label htmlFor={`reserve-qty-${i}`}>{`Quantity (line ${i + 1})`}</label>
                <input
                  type="number" min="1" step="1"
                  id={`reserve-qty-${i}`}
                  name={`reserveQty${i}`}
                  value={line.quantity === null ? '' : String(line.quantity)}
                  onChange={e => p.onChangeLine(i, { quantity: e.target.value === '' ? null : Number(e.target.value) })}
                />
                {p.lines.length > 1 && (
                  <button type="button" aria-label={`Remove line ${i + 1}`} onClick={() => p.onRemoveLine(i)}>
                    Remove line
                  </button>
                )}
              </div>
            ))}
            <button type="button" onClick={p.onAddLine}>Add another part</button>
            <button type="submit">Review reservation</button>
            <button type="button" onClick={p.onCancel}>Cancel</button>
          </>
        )}
        {p.confirming && (
          <>
            <p>Reserve the following for job {jobLabel(p.job)}?</p>
            <ul>
              {p.lines.map((line, i) => (
                <li key={i}>{`${line.quantity} x ${p.partName(line.partId)}`}</li>
              ))}
            </ul>
            <button type="submit">Confirm reservation</button>
            <button type="button" onClick={p.onBack}>Back</button>
            <button type="button" onClick={p.onCancel}>Cancel</button>
          </>
        )}
      </fieldset>
    </form>
  );
}