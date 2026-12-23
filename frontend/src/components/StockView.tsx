import { useStock } from '../hooks/useStock';
import './StockView.css';

interface Props {
  /** Changing this value reloads the stock (used after a granted reservation). */
  reloadSignal: number;
}

export default function StockView({ reloadSignal }: Props) {
  const { parts, errorMessage, loadParts } = useStock(reloadSignal);

  return (
    <div className="stock-view">
      <div className="card">
        <h2>Parts stock</h2>
        {parts.length > 0 && (
          <table>
            <thead>
              <tr><th>Part</th><th>Available</th></tr>
            </thead>
            <tbody>
              {parts.map(part => (
                <tr key={part.id}>
                  <td>{part.name}</td>
                  <td>{part.available}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {parts.length === 0 && !errorMessage && <p>No parts in stock.</p>}
        {errorMessage && <p className="error" role="alert">{errorMessage}</p>}
        <button type="button" onClick={loadParts}>Refresh stock</button>
      </div>
    </div>
  );
}