import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, setRole, setToken } from '../api/client';

export function LoginPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [orgName, setOrgName] = useState('');
  const [role, setRole] = useState('библиотекарь');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === 'login') {
        const res = await api.login({ email, password });
        setToken(res.access_token);
        const profile = await api.me();
        setRole(profile);
      } else {
        await api.register({
          full_name: fullName,
          email,
          password,
          role,
          org_name: orgName,
        });
        const res = await api.login({ email, password });
        setToken(res.access_token);
        const profile = await api.me();
        setRole(profile);
      }
      navigate('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка авторизации');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: 460, marginTop: 40 }}>
      <h1>Вход в платформу</h1>
      <p className="muted">Личный кабинет специалиста. Войдите или зарегистрируйтесь.</p>

      <div className="card">
        <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
          <button
            type="button"
            className={mode === 'login' ? 'btn' : 'btn btn--ghost'}
            onClick={() => setMode('login')}
            style={{ flex: 1 }}
          >
            Вход
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'btn' : 'btn btn--ghost'}
            onClick={() => setMode('register')}
            style={{ flex: 1 }}
          >
            Регистрация
          </button>
        </div>

        <form onSubmit={submit}>
          {mode === 'register' && (
            <>
              <div className="field">
                <label htmlFor="fullName">ФИО</label>
                <input id="fullName" type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
              </div>
              <div className="field">
                <label htmlFor="orgName">Организация</label>
                <input id="orgName" type="text" value={orgName} onChange={(e) => setOrgName(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="role">Роль</label>
                <select id="role" value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="библиотекарь">Библиотекарь</option>
                  <option value="педагог">Педагог</option>
                  <option value="сотрудник соцучреждения">Сотрудник соцучреждения</option>
                </select>
              </div>
            </>
          )}
          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="password">Пароль</label>
            <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>
          {error && <div className="error">{error}</div>}
          <button type="submit" className="btn" disabled={loading || !email || !password} style={{ width: '100%' }}>
            {loading ? 'Подождите…' : mode === 'login' ? 'Войти' : 'Зарегистрироваться'}
          </button>
        </form>

        {mode === 'login' && (
          <p className="muted" style={{ marginTop: 16, fontSize: '0.85rem' }}>
            Демо-данные: специалист — anna@example.com / specialist1234; администратор — admin@korni.ru / AdminPass123!
          </p>
        )}
      </div>
    </div>
  );
}