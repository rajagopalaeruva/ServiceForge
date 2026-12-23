import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App';
import * as techApi from './services/technicianService';
import * as partsApi from './services/partsService';

vi.mock('./services/technicianService');
vi.mock('./services/partsService');

const job = { id: 3, technicianId: 1, customerName: 'Globex', startTime: '2026-07-10T10:00:00',
  endTime: '2026-07-10T12:00:00', status: 'SCHEDULED' as const };

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(techApi.getTechnicians).mockResolvedValue([{ id: 1, name: 'Jordan Reyes', region: 'North' }]);
  vi.mocked(techApi.getJobsForTechnician).mockResolvedValue([job]);
  vi.mocked(partsApi.getParts).mockResolvedValue([{ id: 4, name: 'Thermostat', available: 3 }]);
});

describe('App', () => {
  it('shows the ServiceForge heading', async () => {
    render(<App />);
    expect(screen.getByRole('heading', { name: 'ServiceForge' })).toBeTruthy();
    await screen.findByText('Globex');
  });

  it('shows the subtitle with the real em dash U+2014', async () => {
    render(<App />);
    expect(screen.getByText('Feature 1 \u2014 Technician Availability Calendar')).toBeTruthy();
    await screen.findByText('Globex');
  });

  it('reloads the stock after a granted reservation', async () => {
    vi.mocked(partsApi.reserveParts).mockResolvedValue({ jobId: 3, reserved: [{ partId: 4, quantity: 2 }] });
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('Globex');
    await screen.findByText('Thermostat');
    vi.mocked(partsApi.getParts).mockResolvedValue([{ id: 4, name: 'Thermostat', available: 1 }]);
    await user.click(screen.getByRole('button', { name: /^Reserve parts for job #3/ }));
    await screen.findByRole('option', { name: /Thermostat/ });
    await user.selectOptions(screen.getByLabelText('Part (line 1)'), String(4));
    await user.type(screen.getByLabelText('Quantity (line 1)'), '2');
    await user.click(screen.getByRole('button', { name: 'Review reservation' }));
    await user.click(screen.getByRole('button', { name: 'Confirm reservation' }));
    await vi.waitFor(() => expect(screen.getAllByRole('cell').some(c => c.textContent === '1')).toBe(true));
  });
});