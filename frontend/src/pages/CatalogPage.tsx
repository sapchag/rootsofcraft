import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { ProgramCard } from '../types';
import { ProgramGrid } from '../components/ProgramCard';

export function CatalogPage() {
  const [programs, setPrograms] = useState<ProgramCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState({ age: '', tree_type: '', max_duration: '' });

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .programs({
        age: filters.age,
        tree_type: filters.tree_type,
        max_duration: filters.max_duration,
      })
      .then(setPrograms)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [filters]);

  return (
    <div className="container">
      <h1>Каталог программ</h1>
      <p className="muted">Выберите программу под вашу группу или настройте фильтры.</p>

      <form className="filter-bar" onSubmit={(e) => e.preventDefault()}>
        <div className="field">
          <label htmlFor="age">Возраст ребёнка</label>
          <input
            id="age"
            type="number"
            min="1"
            max="18"
            value={filters.age}
            onChange={(e) => setFilters({ ...filters, age: e.target.value })}
            placeholder="Например, 9"
          />
        </div>
        <div className="field">
          <label htmlFor="tree">Порода дерева</label>
          <select
            id="tree"
            value={filters.tree_type}
            onChange={(e) => setFilters({ ...filters, tree_type: e.target.value })}
          >
            <option value="">Все</option>
            <option value="сосна">сосна</option>
            <option value="дуб">дуб</option>
            <option value="берёза">берёза</option>
            <option value="ель">ель</option>
            <option value="липа">липа</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="dur">Макс. длительность (мин)</label>
          <input
            id="dur"
            type="number"
            min="1"
            value={filters.max_duration}
            onChange={(e) => setFilters({ ...filters, max_duration: e.target.value })}
            placeholder="Например, 60"
          />
        </div>
      </form>

      {error && <div className="error">{error}</div>}
      {loading && <div className="loader" role="status">Загрузка программ…</div>}
      {!loading && !error && programs.length === 0 && (
        <div className="empty">
          <p>Программы не найдены</p>
          <p className="muted">Попробуйте изменить фильтры.</p>
        </div>
      )}
      {!loading && !error && programs.length > 0 && <ProgramGrid programs={programs} />}
    </div>
  );
}