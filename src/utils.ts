import type { Progress, Question } from './types'

const STORAGE_KEY = 'electronics-trainer-progress-v1'

export function loadProgress(): Progress {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as Progress) : {}
  } catch {
    return {}
  }
}

export function saveProgress(progress: Progress): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(progress))
  } catch {
    // приватный режим iOS — просто работаем без сохранения
  }
}

export function resetProgress(): void {
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch {
    // ignore
  }
}

/** Перемешивание по Фишеру–Йетсу */
export function shuffle<T>(items: readonly T[]): T[] {
  const result = [...items]
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[result[i], result[j]] = [result[j], result[i]]
  }
  return result
}

/**
 * Сессия без повторов: каждый вопрос встречается один раз.
 * В смешанном режиме сначала идут LESS прорешанные вопросы.
 */
export function buildSession(questions: readonly Question[], mixed: boolean, progress: Progress): Question[] {
  if (!mixed) return shuffle(questions)
  const weight = (q: Question) => {
    const s = progress[q.id]
    return s ? s.correct + s.wrong : 0
  }
  const sorted = [...questions].sort((a, b) => weight(a) - weight(b))
  // перемешиваем внутри групп с одинаковым весом
  return shuffle(sorted.map((q, i) => ({ q, i, w: weight(q) })))
    .sort((a, b) => a.w - b.w)
    .map((x) => x.q)
}

export function accuracy(progress: Progress, questions: readonly Question[]): number {
  let correct = 0
  let total = 0
  for (const q of questions) {
    const s = progress[q.id]
    if (!s) continue
    correct += s.correct
    total += s.correct + s.wrong
  }
  return total ? Math.round((correct / total) * 100) : 0
}

export const LETTERS = ['А', 'Б', 'В', 'Г', 'Д', 'Е']
