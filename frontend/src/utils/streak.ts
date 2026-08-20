import Taro from '@tarojs/taro'

const DATE_KEY = 'learn_streak_date'
const COUNT_KEY = 'learn_streak_count'

export function todayKey() {
  const d = new Date()
  const m = `${d.getMonth() + 1}`.padStart(2, '0')
  const day = `${d.getDate()}`.padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

export function getStreak(): number {
  return Number(Taro.getStorageSync(COUNT_KEY) || 0)
}

export function bumpStreak(): number {
  const today = todayKey()
  const last = String(Taro.getStorageSync(DATE_KEY) || '')
  let count = Number(Taro.getStorageSync(COUNT_KEY) || 0)
  if (last === today) return count || 1

  const y = new Date()
  y.setDate(y.getDate() - 1)
  const ym = `${y.getMonth() + 1}`.padStart(2, '0')
  const yd = `${y.getDate()}`.padStart(2, '0')
  const yesterday = `${y.getFullYear()}-${ym}-${yd}`

  count = last === yesterday ? count + 1 : 1
  Taro.setStorageSync(DATE_KEY, today)
  Taro.setStorageSync(COUNT_KEY, count)
  return count
}

export function applyServerStreak(count: number, lastDate?: string | null) {
  Taro.setStorageSync(COUNT_KEY, Number(count) || 0)
  if (lastDate) {
    Taro.setStorageSync(DATE_KEY, String(lastDate).slice(0, 10))
  }
}
