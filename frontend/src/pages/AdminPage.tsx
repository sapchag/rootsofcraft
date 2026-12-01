import { useEffect, useState } from 'react';
import { api, AdminProgram, AdminSession, AdminStats } from '../api/client';

type Tab = 'programs' | 'sessions';

export function AdminPage() {
  const [tab, setTab] = useState<Tab>('programs');
  const [error, setError] = useState<string | null>(null);

  return (
    <div className="container">
      <h1>Административная панель</h1>
      <p className="muted">Управление контентом и просмотр отчётов о занятиях.</p>

      <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        <button
          type="button"
          className={tab === 'programs' ? 'btn' : 'btn btn--ghost'}
          onClick={() => setTab('programs')}
        >
          Программы и материалы
        </button>
        <button
          type="button"
          className={tab === 'sessions' ? 'btn' : 'btn btn--ghost'}
          onClick={() => setTab('sessions')}
        >
          Отчёты и статистика
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {tab === 'programs' ? (
        <ProgramsPanel onError={setError} />
      ) : (
        <SessionsPanel onError={setError} />
      )}
    </div>
  );
}

function ProgramsPanel({ onError }: { onError: (e: string | null) => void }) {
  const [programs, setPrograms] = useState<AdminProgram[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [selected, setSelected] = useState<AdminProgram | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    setLoading(true);
    api
      .adminPrograms()
      .then(setPrograms)
      .catch((e) => onError(e.message))
      .finally(() => setLoading(false));
  }, [reload, onError]);

  const publish = async (id: string) => {
    try {
      await api.publishProgram(id);
      setReload((r) => r + 1);
    } catch (e) {
      onError(e instanceof Error ? e.message : 'Ошибка публикации');
    }
  };

  return (
    <div>
      {loading && <div className="loader" role="status">Загрузка программ…</div>}

      {!loading && (
        <>
          <div className="card" style={{ marginBottom: 16 }}>
            <h3>Программы ({programs.length})</h3>
            <table className="table">
              <thead>
                <tr>
                  <th>Название</th>
                  <th>Возраст</th>
                  <th>Длительность</th>
                  <th>Статус</th>
                  <th>Материалы</th>
                  <th>Действия</th>
                </tr>
              </thead>
              <tbody>
                {programs.map((p) => (
                  <tr key={p.id}>
                    <td>{p.title}</td>
                    <td>{p.age_min}–{p.age_max}</td>
                    <td>{p.duration_minutes} мин</td>
                    <td>
                      <span className="badge badge--tag">{p.status}</span>
                    </td>
                    <td>{p.materials_count}</td>
                    <td>
                      <button type="button" className="btn btn--secondary" onClick={() => setSelected(p)}>
                        Материалы
                      </button>{' '}
                      {p.status === 'черновик' && (
                        <button type="button" className="btn" onClick={() => publish(p.id)}>
                          Опубликовать
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {programs.length === 0 && <p className="muted">Программ пока нет.</p>}
          </div>

          {showForm ? (
            <CreateProgramForm
              onDone={() => {
                setShowForm(false);
                setReload((r) => r + 1);
              }}
              onError={onError}
            />
          ) : (
            <button type="button" className="btn" onClick={() => setShowForm(true)}>
              + Создать программу
            </button>
          )}

          {selected && (
            <MaterialsPanel program={selected} onClose={() => setSelected(null)} onError={onError} />
          )}
        </>
      )}
    </div>
  );
}

function CreateProgramForm({
  onDone,
  onError,
}: {
  onDone: () => void;
  onError: (e: string | null) => void;
}) {
  const [form, setForm] = useState({
    title: '',
    description: '',
    age_min: '7',
    age_max: '12',
    duration_minutes: '60',
    scenario: '',
    tree_type: 'сосна',
    craft_type: '',
    required_tools: '',
    safety_instructions: '',
  });
  const [saving, setSaving] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createProgram({
        title: form.title,
        description: form.description,
        age_min: Number(form.age_min),
        age_max: Number(form.age_max),
        duration_minutes: Number(form.duration_minutes),
        scenario: form.scenario,
        tree_type: form.tree_type,
        craft_type: form.craft_type || null,
        required_tools: form.required_tools
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        safety_instructions: form.safety_instructions,
      });
      onDone();
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Ошибка создания программы');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card" style={{ marginTop: 16 }}>
      <h3>Новая программа</h3>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="p-title">Название</label>
          <input id="p-title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="p-desc">Описание</label>
          <textarea id="p-desc" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </div>
        <div className="grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
          <div className="field">
            <label htmlFor="p-agemin">Возраст от</label>
            <input id="p-agemin" type="number" min="1" max="18" value={form.age_min} onChange={(e) => setForm({ ...form, age_min: e.target.value })} />
          </div>
          <div className="field">
            <label htmlFor="p-agemax">Возраст до</label>
            <input id="p-agemax" type="number" min="1" max="18" value={form.age_max} onChange={(e) => setForm({ ...form, age_max: e.target.value })} />
          </div>
          <div className="field">
            <label htmlFor="p-dur">Длительность (мин)</label>
            <input id="p-dur" type="number" min="1" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} />
          </div>
        </div>
        <div className="field">
          <label htmlFor="p-scenario">Сценарий занятия</label>
          <textarea id="p-scenario" value={form.scenario} onChange={(e) => setForm({ ...form, scenario: e.target.value })} />
        </div>
        <div className="grid" style={{ gridTemplateColumns: 'repeat(2, 1fr)', gap: 8 }}>
          <div className="field">
            <label htmlFor="p-tree">Порода дерева</label>
            <select id="p-tree" value={form.tree_type} onChange={(e) => setForm({ ...form, tree_type: e.target.value })}>
              <option value="сосна">сосна</option>
              <option value="дуб">дуб</option>
              <option value="берёза">берёза</option>
              <option value="ель">ель</option>
              <option value="липа">липа</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="p-craft">Вид ремесла</label>
            <input id="p-craft" value={form.craft_type} onChange={(e) => setForm({ ...form, craft_type: e.target.value })} />
          </div>
        </div>
        <div className="field">
          <label htmlFor="p-tools">Необходимые инструменты (через запятую)</label>
          <input id="p-tools" value={form.required_tools} onChange={(e) => setForm({ ...form, required_tools: e.target.value })} placeholder="ножницы, клей ПВА" />
        </div>
        <div className="field">
          <label htmlFor="p-safety">Техника безопасности (обязательна)</label>
          <textarea id="p-safety" required value={form.safety_instructions} onChange={(e) => setForm({ ...form, safety_instructions: e.target.value })} />
        </div>
        <button type="submit" className="btn" disabled={saving}>
          {saving ? 'Сохранение…' : 'Сохранить программу'}
        </button>
      </form>
    </div>
  );
}

function MaterialsPanel({
  program,
  onClose,
  onError,
}: {
  program: AdminProgram;
  onClose: () => void;
  onError: (e: string | null) => void;
}) {
  const [materials, setMaterials] = useState<{ id: number; name: string; material_type: string; url: string }[]>([]);
  const [form, setForm] = useState({ name: '', material_type: 'видео', url: '' });
  const [reload, setReload] = useState(0);

  useEffect(() => {
    api
      .materials(program.id)
      .then((list) =>
        setMaterials(
          list.map((m, i) => ({ ...m, id: i + 1 })),
        ),
      )
      .catch((e) => onError(e.message));
  }, [program.id, reload, onError]);

  // Используем админ-список материалов через прямой API к созданию/удалению
  const addMaterial = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createMaterial(program.id, form);
      setForm({ name: '', material_type: 'видео', url: '' });
      setReload((r) => r + 1);
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Ошибка привязки материала');
    }
  };

  return (
    <div className="card" style={{ marginTop: 16 }}>
      <h3>Материалы программы «{program.title}»</h3>
      <button type="button" className="btn btn--ghost" onClick={onClose}>
        Закрыть
      </button>

      <table className="table">
        <thead>
          <tr>
            <th>Название</th>
            <th>Тип</th>
            <th>Ссылка</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {materials.map((m) => (
            <tr key={m.id}>
              <td>{m.name}</td>
              <td>{m.material_type}</td>
              <td>
                <a href={m.url} target="_blank" rel="noopener noreferrer">
                  Открыть
                </a>
              </td>
              <td>
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={async () => {
                    try {
                      await api.deleteMaterial(m.id);
                      setReload((r) => r + 1);
                    } catch (err) {
                      onError(err instanceof Error ? err.message : 'Ошибка удаления');
                    }
                  }}
                >
                  Удалить
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {materials.length === 0 && <p className="muted">Материалов нет.</p>}

      <h3>Добавить материал</h3>
      <form onSubmit={addMaterial} className="grid" style={{ gridTemplateColumns: 'repeat(4, 1fr)', gap: 8, alignItems: 'end' }}>
        <div className="field">
          <label htmlFor="m-name">Название</label>
          <input id="m-name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="m-type">Тип</label>
          <select id="m-type" value={form.material_type} onChange={(e) => setForm({ ...form, material_type: e.target.value })}>
            <option value="текст">текст</option>
            <option value="презентация">презентация</option>
            <option value="видео">видео</option>
            <option value="квиз">квиз</option>
            <option value="инструкция">инструкция</option>
            <option value="фотография">фотография</option>
            <option value="перечень материалов">перечень материалов</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="m-url">URL (https://)</label>
          <input id="m-url" required value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} placeholder="https://…" />
        </div>
        <button type="submit" className="btn">
          Добавить
        </button>
      </form>
    </div>
  );
}

function SessionsPanel({ onError }: { onError: (e: string | null) => void }) {
  const [sessions, setSessions] = useState<AdminSession[]>([]);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([api.adminSessions(), api.adminStats()])
      .then(([s, st]) => {
        setSessions(s);
        setStats(st);
      })
      .catch((e) => onError(e.message))
      .finally(() => setLoading(false));
  }, [onError]);

  if (loading) {
    return <div className="loader" role="status">Загрузка отчётов…</div>;
  }

  return (
    <div>
      {stats && (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Сводная статистика</h3>
          <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))' }}>
            <div>
              <div className="muted">Программ</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{stats.programs_total}</div>
              <div className="muted">опубликовано: {stats.programs_published}</div>
            </div>
            <div>
              <div className="muted">Специалистов</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{stats.specialists_total}</div>
            </div>
            <div>
              <div className="muted">Занятий</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{stats.sessions_total}</div>
            </div>
            <div>
              <div className="muted">Участников</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{stats.participants_total}</div>
            </div>
          </div>
          {stats.top_programs.length > 0 && (
            <div style={{ marginTop: 12 }}>
              <strong>Топ программ:</strong>
              <ul>
                {stats.top_programs.map((t, i) => (
                  <li key={i}>
                    {t.program_id} — {t.sessions} занятий, {t.participants} участников
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      <div className="card">
        <h3>Отчёты о занятиях ({sessions.length})</h3>
        <table className="table">
          <thead>
            <tr>
              <th>Дата</th>
              <th>Программа</th>
              <th>Специалист</th>
              <th>Площадка</th>
              <th>Участников</th>
              <th>Комментарий</th>
            </tr>
          </thead>
          <tbody>
            {sessions.map((s) => (
              <tr key={s.id}>
                <td>{s.date?.slice(0, 10)}</td>
                <td>{s.program_title || s.program_id}</td>
                <td>{s.specialist_name || s.specialist_id || '—'}</td>
                <td>{s.venue}</td>
                <td>{s.participants_count}</td>
                <td>{s.comment || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {sessions.length === 0 && <p className="muted">Отчётов пока нет.</p>}
      </div>
    </div>
  );
}