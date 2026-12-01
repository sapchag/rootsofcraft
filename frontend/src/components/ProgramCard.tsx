import type { ProgramCard } from '../types';
import { Link } from 'react-router-dom';

interface Props {
  programs: ProgramCard[];
}

export function ProgramCardComp({ program }: { program: ProgramCard }) {
  return (
    <article className="card">
      <h2>
        <Link to={`/programs/${program.id}`}>{program.title}</Link>
      </h2>
      <p className="muted">{program.description}</p>
      <div>
        <span className="badge badge--tag">Возраст {program.age_min}–{program.age_max} лет</span>{' '}
        <span className="badge badge--tag">{program.duration_minutes} мин</span>
        {program.tree_type && <span className="badge badge--tag">{program.tree_type}</span>}
        {program.craft_type && <span className="badge badge--tag">{program.craft_type}</span>}
      </div>
    </article>
  );
}

export function ProgramGrid({ programs }: Props) {
  return (
    <div className="grid grid--programs">
      {programs.map((p) => (
        <ProgramCardComp key={p.id} program={p} />
      ))}
    </div>
  );
}