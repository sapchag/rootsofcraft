import { useState } from 'react';
import { api } from '../api/client';
import { MatchResults } from '../components/MatchResults';
import type { MatchResponse } from '../types';

export function MatchPage() {
  const [form, setForm] = useState({
    age: '9',
    participants_count: '8',
    duration_minutes: '60',
    available_tools: '',
    venue_conditions: '',
  });
  const [data, setData] = useState<MatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setData(null);
    const available_tools = form.available_tools
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    try {
      const res = await api.match({
        age: Number(form.age),
        participants_count: Number(form.participants_count),
        duration_minutes: Number(form.duration_minutes),
        available_tools,
        venue_conditions: form.venue_conditions,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка подбора');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <h1>Подбор занятия</h1>
      <p className="muted">Укажите параметры группы — система предложит подходящие программы.</p>

      <form className="card" onSubmit={submit}>
        <div className="field">
          <label htmlFor="age">Возраст детей</label>
          <input
            id="age"
            type="number"
            min="1"
            max="18"
            value={form.age}
            onChange={(e) => setForm({ ...form, age: e.target.value })}
          />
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
        </div>
        <div className="field">
          <label htmlFor="dur">Длительность (мин)</label>
          <input
            id="dur"
            type="number"
            min="1"
            value={form.duration_minutes}
            onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="tools">Доступные инструменты (через запятую)</label>
          <input
            id="tools"
            type="text"
            value={form.available_tools}
            onChange={(e) => setForm({ ...form, available_tools: e.target.value })}
            placeholder="ножницы, клей ПВА"
          />
        </div>
        <div className="field">
          <label htmlFor="venue">Условия площадки</label>
          <textarea
            id="venue"
            value={form.venue_conditions}
            onChange={(e) => setForm({ ...form, venue_conditions: e.target.value })}
            placeholder="Например, есть столы и стулья"
          />
        </div>
        <button type="submit" className="btn" disabled={loading}>
          {loading ? 'Подбираем…' : 'Подобрать занятие'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}
      <MatchResults data={data} loading={loading} />
    </div>
  );
}