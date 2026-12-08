import type { QuizResult } from './QuizScreen'
import { Icon } from './Icon'

interface Props {
  result: QuizResult
  title: string
  onRetryWrong: () => void
  onRestart: () => void
  onHome: () => void
}

export function ResultScreen({ result, title, onRetryWrong, onRestart, onHome }: Props) {
  const percent = result.total ? Math.round((result.correct / result.total) * 100) : 0
  const grade = percent >= 90 ? 'Отличный результат!' : percent >= 70 ? 'Хороший результат!' : percent >= 50 ? 'Есть над чем поработать' : 'Повторите тему ещё раз'

  return (
    <div className="screen result-screen">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true"><Icon name="check" size={22} /></span>
          <div><h1>Результат</h1><p>{title}</p></div>
        </div>
      </header>

      <div className="result-card">
        <div className="score-ring" style={{ '--score': `${percent}%` } as React.CSSProperties}>
          <div className="score-inner">
            <strong>{percent}%</strong>
            <span>верно</span>
          </div>
        </div>
        <h2>{grade}</h2>
        <p className="result-line">{result.correct} правильных · {result.total - result.correct} ошибок · {result.total} вопросов</p>
      </div>

      <div className="result-actions">
        {result.wrong.length > 0 && (
          <button className="primary-button" onClick={onRetryWrong}>
            <span>Повторить ошибки ({result.wrong.length})</span>
            <Icon name="reset" size={19} />
          </button>
        )}
        <button className="secondary-button" onClick={onRestart}>
          <Icon name="reset" size={19} />
          <span>Пройти заново</span>
        </button>
        <button className="text-button" onClick={onHome}>К списку тем</button>
      </div>

      {result.wrong.length > 0 && (
        <section className="review">
          <div className="section-heading"><h3>Разбор ошибок</h3><span>{result.wrong.length}</span></div>
          {result.wrong.map((q) => (
            <div className="review-item" key={q.id}>
              <strong>{q.question}</strong>
              <span className="review-answer"><Icon name="check" size={16} /> {q.variants[q.correct]}</span>
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
