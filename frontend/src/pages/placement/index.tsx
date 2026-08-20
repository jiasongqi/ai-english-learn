import { useState, useEffect, useRef } from 'react'
import { View, Text } from '@tarojs/components'
import Taro, { useRouter, useDidShow } from '@tarojs/taro'
import { startPlacement, getCachedUser, setCachedUser } from '../../services/api'
import type { QuizData } from '../../services/api'
import { openStashedQuiz } from '../../utils/quizLaunch'
import './index.scss'

export default function PlacementPage() {
  const router = useRouter()
  const done = router.params.done === '1'
  const cefr = router.params.cefr || ''
  const accuracy = router.params.accuracy || ''
  const hint = router.params.hint ? decodeURIComponent(router.params.hint) : ''
  const [loading, setLoading] = useState(false)
  const [readyQuiz, setReadyQuiz] = useState<QuizData | null>(null)
  const fetchingRef = useRef<Promise<QuizData> | null>(null)

  useDidShow(() => {
    if (done && cefr) {
      const cached = getCachedUser()
      if (cached) setCachedUser({ ...cached, cefr_level: cefr })
    }
  })

  useEffect(() => {
    if (done) return undefined
    import('../quiz/index')
    fetchingRef.current = startPlacement()
      .then((quiz) => {
        setReadyQuiz(quiz)
        return quiz
      })
      .catch((err) => {
        fetchingRef.current = null
        throw err
      })
    fetchingRef.current.catch(() => {})
    return undefined
  }, [done])

  const handleStart = async () => {
    if (loading) return
    setLoading(true)
    try {
      let quiz = readyQuiz
      if (!quiz) {
        try {
          quiz = await (fetchingRef.current || startPlacement())
        } catch {
          quiz = await startPlacement()
        }
      }
      openStashedQuiz(quiz, { placement: true, practice: true }, true)
    } catch (err: any) {
      Taro.showToast({ title: err.message || '定级出题失败', icon: 'none' })
      setLoading(false)
    }
  }

  if (done) {
    return (
      <View className='placement-page'>
        <Text className='hero'>🎯</Text>
        <Text className='title'>推荐等级 {cefr || 'A1'}</Text>
        <Text className='sub'>正确率 {accuracy}% · 已写入你的档案</Text>
        <Text className='hint'>{hint || '按这个等级继续闯关最合适。'}</Text>
        <View className='btn-primary' onClick={() => Taro.switchTab({ url: '/pages/index/index' })}>
          <Text>按这个等级去闯关</Text>
        </View>
      </View>
    )
  }

  return (
    <View className='placement-page'>
      <Text className='hero'>🧭</Text>
      <Text className='title'>CEFR 定级测试</Text>
      <Text className='sub'>8 道由易到难的词汇题，含听音选义，约 2 分钟。不扣爱心。</Text>
      <View className={`btn-primary ${loading ? 'is-loading' : ''}`} onClick={!loading ? handleStart : undefined}>
        <Text>{loading ? '马上开始…' : '开始定级'}</Text>
      </View>
    </View>
  )
}
