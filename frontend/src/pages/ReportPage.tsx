import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { Session, SessionCreated } from '../types';

export function ReportPage() {
  const [form, setForm] = useState({
    specialist_id: 'specialist-1',
    program_id: '',
    date: new Date().toISOString().slice(0, 10),
    venue: '',
    participants_count: '',
    comment: '',
    photo_url: '',
  });
  const [created, setCreated] = useState<SessionCreated | null>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [countError, setCountError] = useState<string | null>(null);

  const loadSessions = () => {
    api
      .sessions({ specialist_id: form.specialist_id })
      .then(setSessions)
      .catch(() => setSessions([]));
  };

  useEffect(() => {
    loadSessions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const count = Number(form.participants_count);
    if (Number.isNaN(count) || count <= 0) {
      setCountError('Укажите положительное количество участников');
      return;
    }
    setCountError(null);
    setError(null);
    setLoading(true);
    try {
      const res = await api.createSession({
        specialist_id: form.specialist_id,
        program_id: form.program_id,
        date: form.date,
        venue: form.venue,
        participants_count: count,
        comment: form.comment,
        photo_url: form.photo_url || undefined,
      });
      setCreated(res);
      loadSessions();
      setForm((f) => ({ ...f, comment: '', participants_count: '' }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка отправки отчёта');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <h1>Отчёт о занятии</h1>
      <p className="muted">Заполните форму после проведённого занятия.</p>

      <form className="card" onSubmit={submit}>
        <div className="field">
          <label htmlFor="sp">ID специалиста</label>
          <input id="sp" type="text" value={form.specialist_id} onChange={(e) => setForm({ ...form, specialist_id: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="prog">ID программы</label>
          <input id="prog" type="text" value={form.program_id} onChange={(e) => setForm({ ...form, program_id: e.target.value })} placeholder="sosna_rezb" />
        </div>
        <div className="field">
          <label htmlFor="date">Дата</label>
          <input id="date" type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="venue">Площадка</label>
          <input id="venue" type="text" value={form.venue} onChange={(e) => setForm({ ...form, venue: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="count">Количество участников</label>
          <input
            id="count"
            type="number"
            min="1"
            value={form.participants_count}
            onChange={(e) => setForm({ ...form, participants_count: e.target.value })}
          />
          {countError && <div className="inline-error">{countError}</div>}
        </div>
        <div className="field">
          <label htmlFor="comment">Комментарий</label>
          <textarea id="comment" value={form.comment} onChange={(e) => setForm({ ...form, comment: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="photo">Ссылка на фото</label>
          <input id="photo" type="text" value={form.photo_url} onChange={(e) => setForm({ ...form, photo_url: e.target.value })} placeholder="https://…" />
        </div>
        <button type="submit" className="btn" disabled={loading}>
          {loading ? 'Отправка…' : 'Отправить отчёт'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}
      {created && (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Отчёт создан</h3>
          <p className="muted">ID: {created.id}</p>
          {created.quality && created.quality.length > 0 ? (
            <div>
              <strong>Предупреждения о неполных данных:</strong>
              <ul>
                {created.quality.map((q, i) => (
                  <li key={i}>{q}</li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="muted">Данные заполнены полностью.</p>
          )}
        </div>
      )}

      <h2 style={{ marginTop: 24 }}>История занятий</h2>
      {sessions.length === 0 ? (
        <p className="muted">Занятий пока нет.</p>
      ) : (
        <div className="card">
          <table className="table">
            <thead>
              <tr>
                <th>Дата</th>
                <th>Программа</th>
                <th>Площадка</th>
                <th>Участников</th>
                <th>Комментарий</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td>{s.date?.slice(0, 10)}</td>
                  <td>{s.program_id}</td>
                  <td>{s.venue}</td>
                  <td>{s.participants_count}</td>
                  <td>{s.comment || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}