import Taro from '@tarojs/taro'
import type { QuizData } from '../services/api'

const PENDING_QUIZ_KEY = 'pending_quiz'

export function stashQuiz(quiz: QuizData) {
  Taro.setStorageSync(PENDING_QUIZ_KEY, quiz)
}

export function takeStashedQuiz(): QuizData | null {
  const quiz = Taro.getStorageSync(PENDING_QUIZ_KEY)
  if (!quiz || typeof quiz !== 'object' || !Array.isArray(quiz.questions)) {
    return null
  }
  Taro.removeStorageSync(PENDING_QUIZ_KEY)
  return quiz as QuizData
}

export function openStashedQuiz(
  quiz: QuizData,
  query: { placement?: boolean; practice?: boolean; pkRoomId?: string } = {},
  redirect = false,
) {
  stashQuiz(quiz)
  const params = ['from=store']
  if (query.placement) params.push('placement=1')
  if (query.practice) params.push('practice=1')
  if (query.pkRoomId) params.push(`pkRoomId=${encodeURIComponent(query.pkRoomId)}`)
  const url = `/pages/quiz/index?${params.join('&')}`
  if (redirect) {
    Taro.redirectTo({ url })
    return
  }
  Taro.navigateTo({ url })
}
