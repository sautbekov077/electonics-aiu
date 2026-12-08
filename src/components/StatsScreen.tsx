import type { Progress, Question, Topic } from '../types'
import { accuracy } from '../utils'
import { Icon } from './Icon'

interface Props {
  topics: Topic[]
  questions: Question[]
  progress: Progress
  onHome: () => void
  onReset: () => void
}

export function StatsScreen({ topics, questions, progress, onHome, onReset }: Props) {
  const answered = questions.filter((q) => progress[q.id]).length
  const totalCorrect = questions.reduce((sum, q) => sum + (progress[q.id]?.correct ?? 0), 0)
  const attempts = questions.reduce((sum, q) => {
    const s = progress[q.id]
    return sum + (s ? s.correct + s.wrong : 0)
  }, 0)

  function handleReset() {
    if (window.confirm('Сбросить весь прогресс? Это действие нельзя отменить.')) onReset()
  }

  return (
    <div className="screen stats-screen">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true"><Icon name="chart" size={22} /></span>
          <div><h1>Прогресс</h1><p>Ваши результаты</p></div>
        </div>
        <button className="icon-button" onClick={onHome} aria-label="К темам">
          <Icon name="close" size={22} />
        </button>
      </header>

      <section className="stats-summary">
        <div className="stat-main">
          <strong>{accuracy(progress, questions)}%</strong>
          <span>общая точность</span>
        </div>
        <div className="stat-grid">
          <div><strong>{answered}<small>/{questions.length}</small></strong><span>вопросов пройдено</span></div>
          <div><strong>{totalCorrect}</strong><span>верных ответов</span></div>
          <div><strong>{attempts}</strong><span>всего попыток</span></div>
        </div>
      </section>

      <div className="section-heading"><h3>По темам</h3><span>Пройдено / всего</span></div>
      <div className="stats-list">
        {topics.map((topic) => {
          const list = questions.filter((q) => q.topic === topic.id)
          const done = list.filter((q) => progress[q.id]).length
          const percent = list.length ? Math.round((done / list.length) * 100) : 0
          return (
            <div className="stat-row" key={topic.id}>
              <span className={`topic-icon topic-icon--${topic.icon}`} aria-hidden="true"><Icon name={topic.icon} size={22} /></span>
              <div className="stat-row-body">
                <div className="stat-row-head"><strong>{topic.title}</strong><span>{done}/{list.length}</span></div>
                <div className="stat-row-bar"><span style={{ width: `${percent}%` }} /></div>
              </div>
            </div>
          )
        })}
      </div>

      <button className="danger-button" onClick={handleReset}>
        <Icon name="reset" size={18} /> Сбросить прогресс
      </button>
      <p className="source-note">Прогресс хранится только на этом устройстве.</p>
    </div>
  )
}
