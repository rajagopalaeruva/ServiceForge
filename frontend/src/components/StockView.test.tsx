import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import StockView from './StockView';
import { ApiRequestError } from '../services/http';
import * as partsApi from '../services/partsService';

vi.mock('../services/partsService');
const getParts = vi.mocked(partsApi.getParts);

const seed = [
  { id: 1, name: 'Capacitor 40\u00b5F', available: 12 },
  { id: 2, name: 'Air filter', available: 25 },
];

beforeEach(() => vi.resetAllMocks());

describe('StockView', () => {
  it('shows one row per part', async () => {
    getParts.mockResolvedValue(seed);
    render(<StockView reloadSignal={0} />);
    await screen.findByText('Air filter');
    const rows = screen.getAllByRole('row').slice(1);
    expect(rows).toHaveLength(2);
    expect(within(rows[1]).getByText('25')).toBeTruthy();
    expect(screen.queryByText('No parts in stock.')).toBeNull();
  });

  it('shows the empty text when there are no parts and no error', async () => {
    getParts.mockResolvedValue([]);
    render(<StockView reloadSignal={0} />);
    await screen.findByText('No parts in stock.');
    expect(screen.queryByRole('table')).toBeNull();
  });

  it('shows the fallback alert on a network failure and recovers on Refresh stock', async () => {
    getParts.mockRejectedValueOnce(new TypeError('Failed to fetch')).mockResolvedValue(seed);
    render(<StockView reloadSignal={0} />);
    expect((await screen.findByRole('alert')).textContent).toBe('Could not load the stock.');
    expect(screen.queryByText('No parts in stock.')).toBeNull();
    await userEvent.setup().click(screen.getByRole('button', { name: 'Refresh stock' }));
    await screen.findByText('Air filter');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('shows the server message when the error has one', async () => {
    getParts.mockRejectedValue(new ApiRequestError(500, { message: 'Stock offline' }));
    render(<StockView reloadSignal={0} />);
    expect((await screen.findByRole('alert')).textContent).toBe('Stock offline');
  });

  it('does not reload by itself, reloads on Refresh stock and when reloadSignal changes', async () => {
    getParts.mockResolvedValue(seed);
    const { rerender } = render(<StockView reloadSignal={0} />);
    await screen.findByText('Air filter');
    expect(getParts).toHaveBeenCalledTimes(1);
    getParts.mockResolvedValue([{ id: 2, name: 'Air filter', available: 24 }]);
    await userEvent.setup().click(screen.getByRole('button', { name: 'Refresh stock' }));
    await screen.findByText('24');
    expect(getParts).toHaveBeenCalledTimes(2);
    rerender(<StockView reloadSignal={1} />);
    await vi.waitFor(() => expect(getParts).toHaveBeenCalledTimes(3));
  });
});