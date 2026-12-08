import { useEffect, useRef, useState } from 'react'
import type { Question } from '../types'
import { LETTERS } from '../utils'
import { Icon } from './Icon'

export interface QuizResult {
  total: number
  correct: number
  wrong: Question[]
}

interface Props {
  session: Question[]
  title: string
  onAnswer: (question: Question, correct: boolean) => void
  onFinish: (result: QuizResult) => void
  onExit: () => void
}

export function QuizScreen({ session, title, onAnswer, onFinish, onExit }: Props) {
  const [index, setIndex] = useState(0)
  const [selected, setSelected] = useState<number | null>(null)
  const results = useRef<{ question: Question; correct: boolean }[]>([])
  const question = session[index]
  const answered = selected !== null
  const isLast = index === session.length - 1

  function choose(i: number) {
    if (answered) return
    const correct = i === question.correct
    setSelected(i)
    results.current.push({ question, correct })
    onAnswer(question, correct)
  }

  function next() {
    if (!answered) return
    if (isLast) {
      const done = results.current
      onFinish({
        total: done.length,
        correct: done.filter((r) => r.correct).length,
        wrong: done.filter((r) => !r.correct).map((r) => r.question)
      })
      return
    }
    setIndex((i) => i + 1)
    setSelected(null)
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (!answered) {
        const key = event.key.toUpperCase()
        const letterIndex = LETTERS.indexOf(key)
        const digit = Number(key)
        const i = letterIndex >= 0 ? letterIndex : digit >= 1 && digit <= question.variants.length ? digit - 1 : -1
        if (i >= 0 && i < question.variants.length) {
          event.preventDefault()
          choose(i)
        }
      } else if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault()
        next()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  if (!question) {
    return (
      <div className="screen quiz-screen">
        <p>Нет вопросов для этого режима.</p>
        <button className="primary-button" onClick={onExit}>К темам</button>
      </div>
    )
  }

  return (
    <div className="screen quiz-screen">
      <header className="quiz-header">
        <button className="icon-button" onClick={onExit} aria-label="Выйти из тренажёра">
          <Icon name="back" size={22} />
        </button>
        <div className="quiz-header-text">
          <strong>{title}</strong>
          <span>Вопрос {index + 1} из {session.length}</span>
        </div>
        <span className="quiz-count">{answered ? (selected === question.correct ? '✓' : '✕') : '•'}</span>
      </header>

      <div className="quiz-progress" aria-hidden="true">
        <span style={{ width: `${((index + (answered ? 1 : 0)) / session.length) * 100}%` }} />
      </div>

      <div className="quiz-body" key={question.id}>
        <div className="question-card">
          <span className="question-label">ВОПРОС {index + 1}</span>
          <h2>{question.question}</h2>

          <div className="variants">
            {question.variants.map((variant, i) => {
              let state = ''
              if (answered) {
                if (i === question.correct) state = 'variant--correct'
                else if (i === selected) state = 'variant--wrong'
                else state = 'variant--muted'
              }
              return (
                <button
                  key={i}
                  className={`variant ${state}`}
                  onClick={() => choose(i)}
                  disabled={answered}
                  aria-label={`Вариант ${LETTERS[i]}: ${variant}`}
                >
                  <span className="variant-letter">{LETTERS[i]}</span>
                  <span className="variant-text">{variant}</span>
                  {answered && i === question.correct && <Icon name="check" size={20} className="variant-mark" />}
                  {answered && i === selected && i !== question.correct && <Icon name="cross" size={18} className="variant-mark" />}
                </button>
              )
            })}
          </div>
        </div>

        {answered && (
          <div className={`feedback ${selected === question.correct ? 'feedback--ok' : 'feedback--bad'}`} role="status">
            <span className="feedback-icon">
              <Icon name={selected === question.correct ? 'check' : 'cross'} size={20} />
            </span>
            <div>
              <strong>{selected === question.correct ? 'Верно!' : 'Неверно'}</strong>
              <span>{selected === question.correct
                ? 'Правильный ответ выбран'
                : `Правильный ответ: ${question.variants[question.correct]}`}</span>
            </div>
          </div>
        )}
      </div>

      <div className="quiz-footer">
        <button className="primary-button" onClick={next} disabled={!answered}>
          <span>{isLast ? 'Показать результат' : 'Следующий вопрос'}</span>
          <Icon name="arrow" size={20} />
        </button>
      </div>
    </div>
  )
}
