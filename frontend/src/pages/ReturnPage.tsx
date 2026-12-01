import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api/client';
import type { CalculatorResponse } from '../types';

export function ReturnPage() {
  const { id = '' } = useParams();
  const [calc, setCalc] = useState<CalculatorResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [participants, setParticipants] = useState('10');

  useEffect(() => {
    const n = Number(participants);
    if (!id || Number.isNaN(n) || n <= 0) return;
    setLoading(true);
    setError(null);
    api
      .calculator(id, n)
      .then(setCalc)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id, participants]);

  return (
    <div className="container">
      <nav aria-label="Хлебные крошки">
        <Link to="/">← Каталог</Link>
      </nav>
      <h1>Расчёт материалов</h1>
      <p className="muted">Укажите количество участников — получите расчёт заготовок и расходных материалов.</p>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="field" style={{ marginBottom: 0 }}>
          <label htmlFor="participants">Количество участников</label>
          <input
            id="participants"
            type="number"
            min="1"
            value={participants}
            onChange={(e) => setParticipants(e.target.value)}
          />
        </div>
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <div className="loader" role="status">Рассчитываем материалы…</div>}

      {!loading && !error && calc && calc.items.length === 0 && (
        <div className="card">
          <p className="empty">Расчёт не настроен</p>
          {calc.notes.map((n, i) => (
            <p key={i} className="muted">
              {n}
            </p>
          ))}
        </div>
      )}

      {!loading && !error && calc && calc.items.length > 0 && (
        <div className="card">
          <table className="table">
            <thead>
              <tr>
                <th>Название</th>
                <th>На участника</th>
                <th>Всего</th>
                <th>Ед.</th>
              </tr>
            </thead>
            <tbody>
              {calc.items.map((it, i) => (
                <tr key={i}>
                  <td>{it.name}</td>
                  <td>{it.quantity_per_person}</td>
                  <td>{it.total_quantity}</td>
                  <td>{it.unit}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {calc.notes.length > 0 && (
            <ul className="muted">
              {calc.notes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}