import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api/client';
import type { ProgramDetail } from '../types';

export function ProgramPage() {
  const { id = '' } = useParams();
  const [program, setProgram] = useState<ProgramDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      setError('Программа не указана');
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    api
      .program(id)
      .then(setProgram)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="container">
        <div className="loader" role="status">Загрузка программы…</div>
      </div>
    );
  }

  if (error || !program) {
    return (
      <div className="container">
        <div className="error">Не удалось загрузить программу{error ? `: ${error}` : ''}</div>
      </div>
    );
  }

  return (
    <div className="container">
      <nav aria-label="Хлебные крошки">
        <Link to="/">← Каталог</Link>
      </nav>
      <h1>{program.title}</h1>
      <p className="muted">{program.description}</p>
      <div>
        <span className="badge badge--tag">Возраст {program.age_min}–{program.age_max} лет</span>{' '}
        <span className="badge badge--tag">{program.duration_minutes} мин</span>
        {program.tree_type && <span className="badge badge--tag">{program.tree_type}</span>}
        {program.craft_type && <span className="badge badge--tag">{program.craft_type}</span>}
      </div>

      {program.safety_instructions && (
        <div className="safety" role="note">
          <strong>Техника безопасности:</strong>
          <p>{program.safety_instructions}</p>
        </div>
      )}

      <h2>Сценарий занятия</h2>
      <pre>{program.scenario || 'Сценарий ещё не добавлен.'}</pre>

      <h2>Медиаматериалы</h2>
      <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))' }}>
        {program.video_url ? (
          <a className="btn" href={program.video_url} target="_blank" rel="noopener noreferrer">
            Открыть видео
          </a>
        ) : (
          <span className="muted">Материал ещё не загружен</span>
        )}
        {program.presentation_url ? (
          <a className="btn btn--secondary" href={program.presentation_url} target="_blank" rel="noopener noreferrer">
            Открыть презентацию
          </a>
        ) : (
          <span className="muted">Материал ещё не загружен</span>
        )}
      </div>

      {program.quiz && program.quiz.title && (
        <div className="card">
          <h3>Квиз: {program.quiz.title}</h3>
          <p className="muted">Вопросов: {program.quiz.questions_count}</p>
        </div>
      )}

      <h2>Требуемые инструменты</h2>
      {program.required_tools && program.required_tools.length > 0 ? (
        <ul>
          {program.required_tools.map((t, i) => (
            <li key={i}>{t}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">Инструменты не указаны.</p>
      )}

      <h2>Материалы</h2>
      {program.materials && program.materials.length > 0 ? (
        <table className="table">
          <thead>
            <tr>
              <th>Название</th>
              <th>Тип</th>
              <th>Ссылка</th>
            </tr>
          </thead>
          <tbody>
            {program.materials.map((m, i) => (
              <tr key={i}>
                <td>{m.name}</td>
                <td>{m.material_type}</td>
                <td>
                  <a href={m.url} target="_blank" rel="noopener noreferrer">
                    Открыть
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="muted">Материалы для этой программы пока не загружены.</p>
      )}
    </div>
  );
}