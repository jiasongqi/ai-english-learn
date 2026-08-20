import { PropsWithChildren, useEffect } from 'react'
import Taro from '@tarojs/taro'
import { getToken, setToken, setCachedUser, getCachedUser, loginByCode, loginDemo, getUserProfile, resolveLogin, clearToken } from './services/api'
import { applyServerStreak } from './utils/streak'
import { applyServerHearts, applyServerCleared } from './utils/hearts'
import './app.scss'

function App({ children }: PropsWithChildren) {
  useEffect(() => {
    const syncUser = (user?: {
      streak_count?: number
      last_streak_date?: string | null
      heart_count?: number
      daily_cleared?: number
      max_hearts?: number
    }) => {
      if (!user) return
      if (user.streak_count != null) {
        applyServerStreak(user.streak_count, user.last_streak_date)
      }
      if (user.heart_count != null) {
        applyServerHearts(user.heart_count, undefined, user.max_hearts)
      }
      if (user.daily_cleared != null) {
        applyServerCleared(user.daily_cleared)
      }
    }

    const startDemoLogin = () => {
      let deviceId = String(Taro.getStorageSync('demo_device_id') || '')
      if (!deviceId) {
        deviceId = `web-${Date.now().toString(36)}`
        Taro.setStorageSync('demo_device_id', deviceId)
      }
      return loginDemo(deviceId)
        .then((data) => {
          setToken(data.token)
          setCachedUser(data.user)
          syncUser(data.user)
        })
        .catch(() => {})
        .finally(() => resolveLogin())
    }

    if (getToken()) {
      resolveLogin()
      getUserProfile()
        .then((profile) => {
          setCachedUser({
            ...(getCachedUser() || {
              id: profile.id,
              nickname: profile.nickname,
              avatar_url: profile.avatar_url,
              total_xp: profile.total_xp,
            }),
            id: profile.id,
            nickname: profile.nickname,
            avatar_url: profile.avatar_url,
            total_xp: profile.total_xp,
            streak_count: profile.streak_count,
            last_streak_date: profile.last_streak_date,
            heart_count: profile.heart_count,
            daily_cleared: profile.daily_cleared,
            max_hearts: profile.max_hearts,
            is_vip: profile.is_vip,
            vip_until: profile.vip_until,
          })
          syncUser(profile)
        })
        .catch(() => {
          if (Taro.getEnv() === Taro.ENV_TYPE.WEB) {
            clearToken()
            startDemoLogin()
          }
        })
    } else if (Taro.getEnv() === Taro.ENV_TYPE.WEB) {
      startDemoLogin()
    } else {
      Taro.login({
        success: async (res) => {
          if (!res.code) { resolveLogin(); return }
          try {
            const data = await loginByCode(res.code)
            setToken(data.token)
            setCachedUser(data.user)
            syncUser(data.user)
          } catch {
            // 登录失败不阻断核心功能
          } finally {
            resolveLogin()
          }
        },
        fail: () => resolveLogin(),
      })
    }
  }, [])

  return children
}

export default App
