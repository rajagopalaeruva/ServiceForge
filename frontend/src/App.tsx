import { useCallback, useState } from 'react';
import StockView from './components/StockView';
import TechnicianCalendar from './components/TechnicianCalendar';

export default function App() {
  // Bumped after a granted reservation so the stock view reloads.
  const [stockReload, setStockReload] = useState(0);
  const onReserved = useCallback(() => setStockReload(n => n + 1), []);

  return (
    <div className="app-shell">
      <h1>ServiceForge</h1>
      <p>{'Feature 1 \u2014 Technician Availability Calendar'}</p>
      <TechnicianCalendar onReserved={onReserved} />
      <StockView reloadSignal={stockReload} />
    </div>
  );
}