import type { MatchResponse, MatchResult } from '../types';

interface Props {
  data: MatchResponse | null;
  loading: boolean;
}

export function MatchResults({ data, loading }: Props) {
  if (loading) {
    return <div className="loader" role="status">Подбор занятия…</div>;
  }

  if (!data) return null;

  if (data.matches.length === 0) {
    return (
      <div className="card">
        <h3>Не нашлись подходящие программы</h3>
        {data.data_gaps && data.data_gaps.length > 0 && (
          <ul>
            {data.data_gaps.map((g, i) => (
              <li key={i}>{g}</li>
            ))}
          </ul>
        )}
        <p className="muted">Попробуйте изменить возраст, количество участников или время занятия.</p>
      </div>
    );
  }

  return (
    <div className="grid">
      {data.matches.map((m) => (
        <MatchCard key={m.program_id} match={m} />
      ))}
    </div>
  );
}

function MatchCard({ match }: { match: MatchResult }) {
  return (
    <div className="card">
      <h2>{match.title}</h2>
      <p>
        <span className="badge badge--tag">Совпадение: {Math.round(match.score * 100)}%</span>
      </p>
      {match.reasons && match.reasons.length > 0 && (
        <ul className="muted">
          {match.reasons.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      )}
    </div>
  );
}