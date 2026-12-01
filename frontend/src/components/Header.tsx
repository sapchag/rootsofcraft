import { NavLink, useNavigate } from 'react-router-dom';
import { clearToken, getStoredRole, getToken } from '../api/client';

export function Header() {
  const navigate = useNavigate();
  const hasToken = Boolean(getToken());
  const role = getStoredRole();
  const isAdmin = Boolean(role?.is_admin);

  const logout = () => {
    clearToken();
    navigate('/login');
  };

  return (
    <header className="header">
      <div className="header__inner">
        <span className="header__brand">Корни ремесла</span>
        <nav className="header__nav" aria-label="Основная навигация">
          <NavLink to="/" end>
            Каталог
          </NavLink>
          <NavLink to="/match">Подбор занятия</NavLink>
          <NavLink to="/chat">AI-методист</NavLink>
          <NavLink to="/report">Отчёт о занятии</NavLink>
          {isAdmin && <NavLink to="/admin">Админ-панель</NavLink>}
        </nav>
        {hasToken && (
          <button type="button" className="btn btn--ghost" onClick={logout} style={{ marginLeft: 'auto' }}>
            Выйти
          </button>
        )}
      </div>
    </header>
  );
}