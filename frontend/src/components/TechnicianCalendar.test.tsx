import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TechnicianCalendar from './TechnicianCalendar';
import { ApiRequestError } from '../services/http';
import * as techApi from '../services/technicianService';
import * as partsApi from '../services/partsService';
import type { Job } from '../types';

vi.mock('../services/technicianService');
vi.mock('../services/partsService');

const techs = [
  { id: 1, name: 'Jordan Reyes', region: 'North' },
  { id: 2, name: 'Priya Nair', region: 'South' },
  { id: 3, name: 'Sam Okafor', region: 'East' },
];
const job = (id: number, customerName: string, startTime: string, status: Job['status'] = 'SCHEDULED'): Job =>
  ({ id, technicianId: 1, customerName, startTime, endTime: startTime.replace('T09', 'T11'), status });
const acme = job(1, 'Acme Corp', '2026-07-10T09:00:00');
const northwind = job(2, 'Northwind Traders', '2026-07-10T14:00:00');
const globex = job(3, 'Globex', '2026-07-10T10:00:00');
const parts = [
  { id: 4, name: 'Thermostat', available: 3 },
  { id: 5, name: 'Refrigerant valve', available: 0 },
];

const jobsFor = vi.mocked(techApi.getJobsForTechnician);

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(techApi.getTechnicians).mockResolvedValue(techs);
  jobsFor.mockImplementation(async id => (id === 1 ? [northwind, acme] : id === 2 ? [globex] : []));
  vi.mocked(partsApi.getParts).mockResolvedValue(parts);
});

async function openCalendar(onReserved = vi.fn()) {
  const user = userEvent.setup();
  render(<TechnicianCalendar onReserved={onReserved} />);
  await screen.findByText('Acme Corp');
  return { user, onReserved };
}

describe('technician list and jobs', () => {
  it('lists technicians, selects the first in bold and shows its jobs sorted by start', async () => {
    await openCalendar();
    expect(screen.getByRole('button', { name: 'Jordan Reyes (North)' }).style.fontWeight).toBe('bold');
    expect(screen.getByRole('button', { name: 'Priya Nair (South)' }).style.fontWeight).toBe('normal');
    const rows = screen.getAllByRole('row').slice(1);
    expect(rows).toHaveLength(2);
    expect(within(rows[0]).getByText('Acme Corp')).toBeTruthy();
    expect(within(rows[1]).getByText('Northwind Traders')).toBeTruthy();
    expect(within(rows[0]).getByText('2026-07-10T09:00:00')).toBeTruthy();
    expect(within(rows[0]).getByText('SCHEDULED')).toBeTruthy();
  });

  it('switches technician and shows the empty text without a table', async () => {
    const { user } = await openCalendar();
    await user.click(screen.getByRole('button', { name: 'Priya Nair (South)' }));
    await screen.findByText('Globex');
    expect(screen.getAllByRole('row')).toHaveLength(2);
    await user.click(screen.getByRole('button', { name: 'Sam Okafor (East)' }));
    await screen.findByText('No jobs scheduled yet.');
    expect(screen.queryByRole('table')).toBeNull();
  });

  it('shows no Reserve parts button for a job that is not SCHEDULED', async () => {
    jobsFor.mockResolvedValue([job(7, 'Done Co', '2026-07-10T09:00:00', 'COMPLETED')]);
    render(<TechnicianCalendar onReserved={vi.fn()} />);
    await screen.findByText('Done Co');
    expect(screen.queryByRole('button', { name: /Reserve parts/ })).toBeNull();
  });

  it('shows nothing when the technician list fails to load', async () => {
    vi.mocked(techApi.getTechnicians).mockRejectedValue(new Error('x'));
    render(<TechnicianCalendar onReserved={vi.fn()} />);
    await screen.findByText('Technicians');
    expect(screen.queryByText('Scheduled jobs')).toBeNull();
  });
});

describe('booking', () => {
  it('asks for all fields and sends no request when one is empty', async () => {
    const { user } = await openCalendar();
    await user.click(screen.getByRole('button', { name: 'Book job' }));
    expect(screen.getByText('Fill in customer name, start time, and end time.')).toBeTruthy();
    expect(techApi.bookJob).not.toHaveBeenCalled();
  });

  it('books, clears the inputs and reloads the jobs', async () => {
    vi.mocked(techApi.bookJob).mockResolvedValue(acme);
    const { user } = await openCalendar();
    await user.type(screen.getByLabelText('Customer name'), 'E2E Customer');
    await user.type(screen.getByLabelText('Start time'), '2026-07-11T10:00');
    await user.type(screen.getByLabelText('End time'), '2026-07-11T11:00');
    await user.click(screen.getByRole('button', { name: 'Book job' }));
    await vi.waitFor(() => expect(jobsFor).toHaveBeenCalledTimes(2));
    expect(techApi.bookJob).toHaveBeenCalledWith({
      technicianId: 1, customerName: 'E2E Customer',
      startTime: '2026-07-11T10:00', endTime: '2026-07-11T11:00',
      priority: 'P3',
    });
    expect((screen.getByLabelText('Customer name') as HTMLInputElement).value).toBe('');
    expect((screen.getByLabelText('Start time') as HTMLInputElement).value).toBe('');
  });

  it('shows the server message on a conflict and keeps the jobs', async () => {
    vi.mocked(techApi.bookJob).mockRejectedValue(
      new ApiRequestError(409, { message: 'conflicts with an existing job (45-minute travel buffer)' }));
    const { user } = await openCalendar();
    await user.type(screen.getByLabelText('Customer name'), 'X');
    await user.type(screen.getByLabelText('Start time'), '2026-07-10T10:00');
    await user.type(screen.getByLabelText('End time'), '2026-07-10T10:30');
    await user.click(screen.getByRole('button', { name: 'Book job' }));
    await screen.findByText(/45-minute travel buffer/);
    expect(screen.getAllByRole('row')).toHaveLength(3);
  });

  it('uses the fallback text for a failure without a server message', async () => {
    vi.mocked(techApi.bookJob).mockRejectedValue(new TypeError('Failed to fetch'));
    const { user } = await openCalendar();
    await user.type(screen.getByLabelText('Customer name'), 'X');
    await user.type(screen.getByLabelText('Start time'), '2026-07-10T10:00');
    await user.type(screen.getByLabelText('End time'), '2026-07-10T10:30');
    await user.click(screen.getByRole('button', { name: 'Book job' }));
    await screen.findByText('Could not book this job.');
  });
});

describe('reserve parts', () => {
  const openForm = async (user: ReturnType<typeof userEvent.setup>) => {
    await user.click(screen.getByRole('button', { name: /^Reserve parts for job #1/ }));
    await screen.findByRole('option', { name: 'Thermostat (3 available)' });
  };

  it('requires a part and a quantity on every line', async () => {
    const { user } = await openCalendar();
    await openForm(user);
    expect(screen.getByText(/Reserve parts for job #1 \(Acme Corp/, { selector: 'legend' })).toBeTruthy();
    await user.click(screen.getByRole('button', { name: 'Review reservation' }));
    expect(screen.getByRole('alert').textContent).toBe('Choose a part and enter a quantity on every line.');
    expect(screen.getByRole('button', { name: 'Review reservation' })).toBeTruthy();
  });

  it('reviews, confirms, shows the status text and notifies the parent', async () => {
    vi.mocked(partsApi.reserveParts).mockResolvedValue({ jobId: 1, reserved: [{ partId: 4, quantity: 2 }] });
    const { user, onReserved } = await openCalendar();
    await openForm(user);
    await user.selectOptions(screen.getByLabelText('Part (line 1)'), 'Thermostat (3 available)');
    await user.type(screen.getByLabelText('Quantity (line 1)'), '2');
    await user.click(screen.getByRole('button', { name: 'Review reservation' }));
    expect(screen.getByText('2 x Thermostat')).toBeTruthy();
    await user.click(screen.getByRole('button', { name: 'Confirm reservation' }));
    await vi.waitFor(() => expect(onReserved).toHaveBeenCalledTimes(1));
    expect(partsApi.reserveParts).toHaveBeenCalledWith(1, { lines: [{ partId: 4, quantity: 2 }] });
    expect(screen.getByRole('status').textContent)
      .toBe('Reserved for job #1 (Acme Corp, 2026-07-10T09:00:00): 2 x Thermostat.');
    expect(screen.queryByRole('group')).toBeNull();
  });

  it('returns to the edit step with the line kept when the server refuses', async () => {
    vi.mocked(partsApi.reserveParts).mockRejectedValue(new ApiRequestError(409, { message: 'Insufficient stock for part 5' }));
    const { user, onReserved } = await openCalendar();
    await openForm(user);
    await user.selectOptions(screen.getByLabelText('Part (line 1)'), 'Refrigerant valve (0 available)');
    await user.type(screen.getByLabelText('Quantity (line 1)'), '1');
    await user.click(screen.getByRole('button', { name: 'Review reservation' }));
    expect(screen.getByText('1 x Refrigerant valve')).toBeTruthy();
    await user.click(screen.getByRole('button', { name: 'Confirm reservation' }));
    await screen.findByText(/Insufficient stock/);
    expect((screen.getByLabelText('Quantity (line 1)') as HTMLInputElement).value).toBe('1');
    expect((screen.getByLabelText('Part (line 1)') as HTMLSelectElement).value).toBe('5');
    expect(onReserved).not.toHaveBeenCalled();
  });

  it('adds and removes lines, cancels, and goes back from the review', async () => {
    const { user } = await openCalendar();
    await openForm(user);
    expect(screen.queryByRole('button', { name: /Remove line/ })).toBeNull();
    await user.click(screen.getByRole('button', { name: 'Add another part' }));
    expect(screen.getByLabelText('Part (line 2)')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Remove line 1' })).toBeTruthy();
    await user.click(screen.getByRole('button', { name: 'Remove line 2' }));
    expect(screen.queryByLabelText('Part (line 2)')).toBeNull();
    expect(screen.queryByRole('button', { name: /Remove line/ })).toBeNull();
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('group')).toBeNull();
    await openForm(user);
    await user.selectOptions(screen.getByLabelText('Part (line 1)'), 'Thermostat (3 available)');
    await user.type(screen.getByLabelText('Quantity (line 1)'), '1');
    await user.click(screen.getByRole('button', { name: 'Review reservation' }));
    await user.click(screen.getByRole('button', { name: 'Back' }));
    expect((screen.getByLabelText('Quantity (line 1)') as HTMLInputElement).value).toBe('1');
  });

  it('shows the fallback text when the parts list cannot be loaded', async () => {
    vi.mocked(partsApi.getParts).mockRejectedValue(new TypeError('Failed to fetch'));
    const { user } = await openCalendar();
    await user.click(screen.getByRole('button', { name: /^Reserve parts for job #1/ }));
    await screen.findByText('Could not load the parts list.');
  });

  it('closes the form and clears the success text when another technician is selected', async () => {
    const { user } = await openCalendar();
    await openForm(user);
    await user.click(screen.getByRole('button', { name: 'Priya Nair (South)' }));
    await screen.findByText('Globex');
    expect(screen.queryByRole('group')).toBeNull();
  });
});