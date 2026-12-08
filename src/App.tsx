import { useEffect, useState } from 'react'
import { questions, topics } from './data/questions'
import type { Progress, Question, TopicId } from './types'
import { buildSession, loadProgress, resetProgress, saveProgress } from './utils'
import { HomeScreen } from './components/HomeScreen'
import { QuizScreen, type QuizResult } from './components/QuizScreen'
import { ResultScreen } from './components/ResultScreen'
import { StatsScreen } from './components/StatsScreen'
import { Icon } from './components/Icon'

type Screen = 'home' | 'quiz' | 'result' | 'stats'

export default function App() {
  const [screen, setScreen] = useState<Screen>('home')
  const [progress, setProgress] = useState<Progress>(loadProgress)
  const [session, setSession] = useState<Question[]>([])
  const [sessionTitle, setSessionTitle] = useState('')
  const [sessionTopic, setSessionTopic] = useState<TopicId | null>(null)
  const [result, setResult] = useState<QuizResult | null>(null)

  useEffect(() => {
    saveProgress(progress)
  }, [progress])

  function start(topic: TopicId | null, only?: Question[]) {
    const list = only ?? (topic === null ? questions : questions.filter((q) => q.topic === topic))
    if (!list.length) return
    const title = only ? 'Повторение ошибок' : topic === null ? 'Все темы' : topics.find((t) => t.id === topic)?.shortTitle ?? ''
    setSessionTopic(topic)
    setSessionTitle(title)
    setSession(buildSession(list, topic === null && !only, progress))
    setScreen('quiz')
    window.scrollTo({ top: 0 })
  }

  function handleAnswer(question: Question, correct: boolean) {
    setProgress((prev) => {
      const old = prev[question.id] ?? { correct: 0, wrong: 0, lastSeen: 0 }
      return {
        ...prev,
        [question.id]: {
          correct: old.correct + (correct ? 1 : 0),
          wrong: old.wrong + (correct ? 0 : 1),
          lastSeen: Date.now()
        }
      }
    })
  }

  function handleReset() {
    resetProgress()
    setProgress({})
  }

  if (screen === 'quiz') {
    return (
      <QuizScreen
        session={session}
        title={sessionTitle}
        onAnswer={handleAnswer}
        onFinish={(r) => { setResult(r); setScreen('result'); window.scrollTo({ top: 0 }) }}
        onExit={() => { setScreen('home'); window.scrollTo({ top: 0 }) }}
      />
    )
  }

  if (screen === 'result' && result) {
    return (
      <ResultScreen
        result={result}
        title={sessionTitle}
        onRetryWrong={() => start(sessionTopic, result.wrong)}
        onRestart={() => start(sessionTopic)}
        onHome={() => setScreen('home')}
      />
    )
  }

  if (screen === 'stats') {
    return <StatsScreen topics={topics} questions={questions} progress={progress} onHome={() => setScreen('home')} onReset={handleReset} />
  }

  return (
    <>
      <HomeScreen topics={topics} questions={questions} progress={progress} onStart={start} onStats={() => setScreen('stats')} />
      <nav className="bottom-nav" aria-label="Навигация">
        <button className="bottom-nav-item is-active">
          <Icon name="book" size={22} /><span>Темы</span>
        </button>
        <button className="bottom-nav-item" onClick={() => setScreen('stats')}>
          <Icon name="chart" size={22} /><span>Прогресс</span>
        </button>
      </nav>
    </>
  )
}
