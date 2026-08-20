import Taro from '@tarojs/taro'
import { todayKey } from './streak'

export const MAX_HEARTS = 5
const COUNT_KEY = 'learn_hearts_count'
const DATE_KEY = 'learn_hearts_date'

function persist(count: number, date: string) {
  Taro.setStorageSync(COUNT_KEY, count)
  Taro.setStorageSync(DATE_KEY, date)
}

/** 读取爱心；跨天自动回满 */
export function getHearts(): number {
  const today = todayKey()
  const date = String(Taro.getStorageSync(DATE_KEY) || '')
  if (date !== today) {
    persist(MAX_HEARTS, today)
    return MAX_HEARTS
  }
  const count = Number(Taro.getStorageSync(COUNT_KEY))
  if (!Number.isFinite(count)) return MAX_HEARTS
  return Math.max(0, Math.min(MAX_HEARTS, count))
}

export function hasHearts(): boolean {
  return getHearts() > 0
}

/** 答错扣 1 颗，最少到 0 */
export function loseHeart(): number {
  const next = Math.max(0, getHearts() - 1)
  persist(next, todayKey())
  return next
}

export function applyServerHearts(count: number, date?: string | null, maxHearts = MAX_HEARTS) {
  const cap = Number(maxHearts) || MAX_HEARTS
  persist(Math.max(0, Math.min(cap, Number(count) || 0)), date ? String(date).slice(0, 10) : todayKey())
}

export function applyServerCleared(count: number) {
  Taro.setStorageSync('learn_daily_cleared', Number(count) || 0)
  Taro.setStorageSync('learn_daily_cleared_date', todayKey())
}

export function getStoredCleared(): number {
  const date = String(Taro.getStorageSync('learn_daily_cleared_date') || '')
  if (date !== todayKey()) return 0
  return Number(Taro.getStorageSync('learn_daily_cleared') || 0)
}
