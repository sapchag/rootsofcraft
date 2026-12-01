import { useState } from 'react';
import { api } from '../api/client';
import type { ChatResponse } from '../types';

interface Message {
  role: 'user' | 'ai';
  text: string;
  confidence?: number;
  sources?: { title: string; relevance: number }[];
}

export function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [context, setContext] = useState({ age: '9', participants_count: '8', program_id: '' });

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    const question = input.trim();
    if (!question || loading) return;
    setError(null);

    const userMsg: Message = { role: 'user', text: question };
    setMessages((m) => [...m, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res: ChatResponse = await api.chat({
        question,
        context: {
          age: Number(context.age),
          participants_count: Number(context.participants_count),
          program_id: context.program_id,
        },
      });
      const aiMsg: Message = {
        role: 'ai',
        text: res.answer,
        confidence: res.confidence,
        sources: res.sources,
      };
      setMessages((m) => [...m, aiMsg]);
    } catch (err) {
      setMessageError(err instanceof Error ? err.message : 'Ошибка AI-методиста');
    } finally {
      setLoading(false);
    }
  };

  const setMessageError = (msg: string) => {
    setError(msg);
    setMessages((m) => [...m, { role: 'ai', text: `Не удалось получить ответ: ${msg}` }]);
  };

  return (
    <div className="container">
      <h1>AI-методист</h1>
      <p className="muted">Спросите про методику, материалы, технику безопасности или подготовку занятия.</p>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(180px,1fr))', gap: 8 }}>
          <div className="field" style={{ marginBottom: 0 }}>
            <label htmlFor="c-age">Возраст</label>
            <input id="c-age" type="number" min="1" max="18" value={context.age} onChange={(e) => setContext({ ...context, age: e.target.value })} />
          </div>
          <div className="field" style={{ marginBottom: 0 }}>
            <label htmlFor="c-count">Участников</label>
            <input id="c-count" type="number" min="1" value={context.participants_count} onChange={(e) => setContext({ ...context, participants_count: e.target.value })} />
          </div>
          <div className="field" style={{ marginBottom: 0 }}>
            <label htmlFor="c-prog">ID программы (необязательно)</label>
            <input id="c-prog" type="text" value={context.program_id} onChange={(e) => setContext({ ...context, program_id: e.target.value })} placeholder="sosna_rezb" />
          </div>
        </div>
      </div>

      <div className="card" style={{ maxHeight: 420, overflowY: 'auto' }} aria-live="polite">
        <div className="chat">
          {messages.length === 0 && !loading && (
            <p className="muted">Задайте вопрос методисту, например:<br />«Как провести занятие по сосне для 12 детей 9–11 лет за 60 минут?»</p>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`chat__msg chat__msg--${m.role}`}>
              <p style={{ margin: 0 }}>{m.text}</p>
              {m.confidence !== undefined && (
                <div className="confidence">
                  Уверенность ответа: {Math.round(m.confidence * 100)}%
                </div>
              )}
              {m.sources && m.sources.length > 0 && (
                <div className="sources">
                  <strong>Источники:</strong>
                  <ul>
                    {m.sources.map((s, j) => (
                      <li key={j}>
                        {s.title} (релевантность {Math.round(s.relevance * 100)}%)
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))}
          {loading && <div className="loader" role="status">AI-методист думает…</div>}
        </div>
      </div>

      <form className="card" onSubmit={send} style={{ marginTop: 16 }}>
        <div className="field" style={{ marginBottom: 8 }}>
          <label htmlFor="q">Ваш вопрос</label>
          <textarea id="q" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Введите вопрос…" />
        </div>
        <button type="submit" className="btn" disabled={loading || !input.trim()}>
          {loading ? 'Отправка…' : 'Задать вопрос'}
        </button>
      </form>
      {error && <div className="error">{error}</div>}
    </div>
  );
}