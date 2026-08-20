import { useCallback, useState } from 'react'
import { View, Text } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import {
  getWrongQuestions,
  generateQuizAsync,
  pollQuizTask,
} from '../../services/api'
import type { WrongQuestionItem } from '../../services/api'
import { pickPronounceText, playEnglish } from '../../utils/pronounce'
import './index.scss'

export default function WrongBookPage() {
  const [items, setItems] = useState<WrongQuestionItem[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [hasMore, setHasMore] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [restudying, setRestudying] = useState(false)

  const loadPage = useCallback((p: number, reset = false) => {
    setLoadingMore(true)
    getWrongQuestions(p, 20)
      .then((data) => {
        setItems((prev) => (reset ? data.items : [...prev, ...data.items]))
        setPage(p)
        setTotal(data.total)
        setHasMore(p * 20 < data.total)
      })
      .catch(() => {
        Taro.showToast({ title: '错题加载失败', icon: 'none' })
      })
      .finally(() => setLoadingMore(false))
  }, [])

  useDidShow(() => {
    loadPage(1, true)
  })

  const handleSpeak = (stem: string, word?: string) => {
    const text = pickPronounceText(stem, word)
    if (!text) {
      Taro.showToast({ title: '本题没有可朗读的英文', icon: 'none' })
      return
    }
    playEnglish(text, true)
  }

  const handleRestudy = async () => {
    if (restudying || items.length === 0) return
    const words = [...new Set(items.map((item) => item.word).filter((word): word is string => Boolean(word)))].slice(0, 8)
    const points = [...new Set(items.map((item) => item.knowledge_point).filter(Boolean))].slice(0, 8)
    const prompt = words.length
      ? `请针对这些到期复习单词出 5 道英语词汇题，必须使用：${words.join(', ')}。题干英文，讲解含中文和例句。`
      : points.length
        ? `请针对我的英语错题薄弱点出 5 道题，覆盖：${points.join('、')}。题干以英文为主，选项可中英混合，讲解含中文和例句。`
        : '请根据英语常见错题（词汇搭配、时态、介词）出 5 道巩固题，题干以英文为主。'

    setRestudying(true)
    Taro.showLoading({ title: '正在出题', mask: true })
    try {
      const { task_id } = await generateQuizAsync(
        prompt,
        5,
        undefined,
        false,
        undefined,
        words.length ? 'cet4' : undefined,
      )
      const quizData = await pollQuizTask(task_id)
      Taro.hideLoading()
      Taro.navigateTo({
        url: `/pages/quiz/index?practice=1&quizData=${encodeURIComponent(JSON.stringify(quizData))}`,
      })
    } catch (err: any) {
      Taro.hideLoading()
      Taro.showToast({ title: err.message || '出题失败', icon: 'none' })
    } finally {
      setRestudying(false)
    }
  }

  return (
    <View className='wrong-book-page'>
      <View className='wrong-book-content'>
        <View className='summary-bar'>
          <Text className='summary-text'>共 {total} 道错题</Text>
          {items.length > 0 && (
            <View className='restudy-btn' onClick={handleRestudy}>
              <Text>{restudying ? '出题中...' : '针对错题再练'}</Text>
            </View>
          )}
        </View>

        {items.length === 0 && !loadingMore ? (
          <View className='empty-list'>
            <Text className='empty-text'>暂无错题，去闯关练一练吧</Text>
          </View>
        ) : (
          <View className='wrong-list'>
            {items.map((item) => {
              const key = `${item.quiz_id}-${item.question_id}`
              const expanded = expandedId === key
              return (
                <View key={key} className='wrong-item'>
                  <View className='wrong-head' onClick={() => setExpandedId(expanded ? null : key)}>
                    <View className='wrong-main'>
                      <Text className='wrong-stem'>{item.stem}</Text>
                      <Text className='wrong-meta'>
                        {item.quiz_title} · {item.knowledge_point || '未分类'}
                      </Text>
                    </View>
                    <View
                      className='speak-btn'
                      onClick={(e) => {
                        e.stopPropagation()
                        handleSpeak(item.stem, item.word)
                      }}
                    >
                      <Text>🔊</Text>
                    </View>
                  </View>
                  {expanded && (
                    <View className='wrong-detail'>
                      {item.options?.map((opt: any) => (
                        <Text
                          key={opt.key}
                          className={`option-line ${
                            item.correct_answer?.includes(opt.key) ? 'is-correct' : ''
                          } ${item.selected_answers?.includes(opt.key) ? 'is-selected' : ''}`}
                        >
                          {opt.key}. {opt.text}
                        </Text>
                      ))}
                      <Text className='answer-line'>
                        你的答案：{item.selected_answers?.join('') || '未作答'} ｜ 正确答案：
                        {item.correct_answer?.join('') || '-'}
                      </Text>
                      <Text className='explain-line'>{item.explanation}</Text>
                    </View>
                  )}
                </View>
              )
            })}
            {hasMore && (
              <View className='load-more' onClick={() => !loadingMore && loadPage(page + 1)}>
                <Text className='load-more-text'>{loadingMore ? '加载中...' : '加载更多'}</Text>
              </View>
            )}
          </View>
        )}
      </View>
    </View>
  )
}
