export type TopicId =
  | 'logic'
  | 'combinational'
  | 'memory'
  | 'counters'
  | 'semiconductors'
  | 'amplifiers'

export interface Topic {
  id: TopicId
  title: string
  shortTitle: string
  description: string
  icon: 'logic' | 'chip' | 'memory' | 'counter' | 'diode' | 'amp'
}

export interface Question {
  id: string
  topic: TopicId
  question: string
  variants: string[]
  correct: number
  source: string
}

export interface QuestionStat {
  correct: number
  wrong: number
  lastSeen: number
}

export type Progress = Record<string, QuestionStat>
