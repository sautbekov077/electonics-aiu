import type { Progress, Question, Topic, TopicId } from '../types'
import { accuracy } from '../utils'
import { Icon } from './Icon'

interface Props {
  topics: Topic[]
  questions: Question[]
  progress: Progress
  onStart: (topic: TopicId | null) => void
  onStats: () => void
}

function topicProgress(topicId: TopicId, questions: Question[], progress: Progress) {
  const list = questions.filter((q) => q.topic === topicId)
  let answered = 0
  let correct = 0
  for (const q of list) {
    const s = progress[q.id]
    if (!s) continue
    answered++
    correct += s.correct > s.wrong ? 1 : 0
  }
  return { total: list.length, answered, correct, percent: list.length ? Math.round((answered / list.length) * 100) : 0 }
}

export function HomeScreen({ topics, questions, progress, onStart, onStats }: Props) {
  const overall = accuracy(progress, questions)
  const answered = questions.filter((q) => progress[q.id]).length

  return (
    <div className="screen home-screen">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            <Icon name="chip" size={22} />
          </span>
          <div>
            <h1>Тренажёр</h1>
            <p>по электронике и схемотехнике</p>
          </div>
        </div>
        <button className="icon-button" onClick={onStats} aria-label="Статистика">
          <Icon name="chart" size={22} />
        </button>
      </header>

      <section className="hero" aria-label="Начать тренировку">
        <div className="hero-glow" aria-hidden="true" />
        <span className="hero-kicker">БАЗА ВОПРОСОВ</span>
        <h2>{questions.length} вопросов<br />по 6 темам</h2>
        <p>Один правильный ответ. Без повторов. Проверьте свои знания.</p>
        <button className="hero-button" onClick={() => onStart(null)}>
          <span>Смешанный тренажёр</span>
          <Icon name="arrow" size={20} />
        </button>
        <div className="hero-progress">
          <div className="hero-progress-track"><span style={{ width: `${overall}%` }} /></div>
          <span>{answered} / {questions.length} пройдено · {overall}% точность</span>
        </div>
      </section>

      <div className="section-heading">
        <h3>Темы</h3>
        <span>Выберите направление</span>
      </div>

      <div className="topic-grid">
        {topics.map((topic) => {
          const p = topicProgress(topic.id, questions, progress)
          return (
            <button className="topic-card" key={topic.id} onClick={() => onStart(topic.id)}>
              <span className={`topic-icon topic-icon--${topic.icon}`} aria-hidden="true">
                <Icon name={topic.icon} size={26} />
              </span>
              <span className="topic-count">{p.total}</span>
              <span className="topic-title">{topic.title}</span>
              <span className="topic-desc">{topic.description}</span>
              <span className="topic-bar">
                <span style={{ width: `${p.percent}%` }} />
              </span>
              <span className="topic-meta">
                {p.answered ? `${p.correct} / ${p.answered} верно` : 'Не начато'}
                <span>{p.percent}%</span>
              </span>
            </button>
          )
        })}
      </div>

      <p className="source-note">
        Ответы сверены с исходными документами и ключами теста в папке «База вопросов».
      </p>
    </div>
  )
}
