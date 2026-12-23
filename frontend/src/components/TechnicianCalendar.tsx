import { canReserve, jobLabel } from '../lib/jobs';
import { useTechnicianCalendar } from '../hooks/useTechnicianCalendar';
import ReserveForm from './ReserveForm';
import SlaBadge from './SlaBadge';
import type { Priority } from '../types';
import './TechnicianCalendar.css';

interface Props {
  /** Called after a granted reservation so the parent can refresh the stock view. */
  onReserved: () => void;
}

export default function TechnicianCalendar({ onReserved }: Props) {
  const c = useTechnicianCalendar(onReserved);

  return (
    <div className="technician-calendar">
      <div className="card">
        <h2>Technicians</h2>
        <ul>
          {c.technicians.map(tech => (
            <li key={tech.id}>
              <button
                type="button"
                onClick={() => c.selectTechnician(tech.id)}
                style={{ fontWeight: tech.id === c.selectedTechnicianId ? 'bold' : 'normal' }}
              >
                {`${tech.name} (${tech.region})`}
              </button>
            </li>
          ))}
        </ul>
      </div>
      {c.selectedTechnicianId !== null && (
        <div className="card">
          <h3>Scheduled jobs</h3>
          {c.jobs.length > 0 && (
            <table>
              <thead>
                <tr><th>Customer</th><th>Start</th><th>End</th><th>Status</th><th>SLA</th><th>Parts</th></tr>
              </thead>
              <tbody>
                {c.jobs.map(job => (
                  <tr key={job.id}>
                    <td>{job.customerName}</td>
                    <td>{job.startTime}</td>
                    <td>{job.endTime}</td>
                    <td>{job.status}</td>
                    <td><SlaBadge job={job} /></td>
                    <td>
                      {canReserve(job) && (
                        <button type="button" onClick={() => c.startReserve(job)}
                                aria-label={'Reserve parts for job ' + jobLabel(job)}>
                          Reserve parts
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {c.jobs.length === 0 && <p>No jobs scheduled yet.</p>}
          <div aria-live="polite" role="status">
            {c.reserveSuccessMessage && <p className="success">{c.reserveSuccessMessage}</p>}
          </div>
          <div role="alert">
            {c.reserveErrorMessage && <p className="error">{c.reserveErrorMessage}</p>}
          </div>
          {c.reservingJob && (
            <ReserveForm
              job={c.reservingJob}
              parts={c.parts}
              lines={c.reserveLines}
              confirming={c.confirming}
              partName={c.partName}
              onChangeLine={c.updateLine}
              onAddLine={c.addLine}
              onRemoveLine={c.removeLine}
              onSubmit={c.submitReserve}
              onBack={c.backToEdit}
              onCancel={c.cancelReserve}
            />
          )}
          <h3>Book a new job</h3>
          <label>
            Customer name
            <input type="text" name="customerName" value={c.newCustomerName}
                   onChange={e => c.setNewCustomerName(e.target.value)} />
          </label>
          <label>
            Start time
            <input type="datetime-local" name="startTime" value={c.newStartTime}
                   onChange={e => c.setNewStartTime(e.target.value)} />
          </label>
          <label>
            End time
            <input type="datetime-local" name="endTime" value={c.newEndTime}
                   onChange={e => c.setNewEndTime(e.target.value)} />
          </label>
          <label>
            Priority
            <select name="priority" value={c.newPriority}
                    onChange={e => c.setNewPriority(e.target.value as Priority)}>
              <option value="P1">P1</option>
              <option value="P2">P2</option>
              <option value="P3">P3</option>
            </select>
          </label>
          <button type="button" onClick={c.bookJob}>Book job</button>
          {c.errorMessage && <p className="error">{c.errorMessage}</p>}
        </div>
      )}
    </div>
  );
}