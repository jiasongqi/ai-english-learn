import { useState, useEffect, useCallback } from 'react'
import { View, Text, Textarea, Image } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { generateQuizAsync, pollQuizTask, getCachedUser, getQuizHistory, waitForLogin, getProgress, getDueReviews } from '../../services/api'
import type { UserBrief, QuizHistoryItem, ReviewItem } from '../../services/api'
import { getStreak } from '../../utils/streak'
import { getHearts, hasHearts, MAX_HEARTS, applyServerHearts, applyServerCleared, getStoredCleared } from '../../utils/hearts'
import { getLevelNodes, getCurrentLevel, LEVEL_COUNT } from '../../utils/levels'
import './index.scss'

type CefrLevel = 'A1' | 'A2' | 'B1' | 'B2' | 'C1' | 'C2'
type WordBank = 'cet4' | 'cet6'

const CEFR_LEVELS: { id: CefrLevel; hint: string }[] = [
  { id: 'A1', hint: '入门' },
  { id: 'A2', hint: '初级' },
  { id: 'B1', hint: '中级' },
  { id: 'B2', hint: '中高' },
  { id: 'C1', hint: '高级' },
  { id: 'C2', hint: '精通' },
]

/** 快捷学习主题：点击后填入输入框并可直接生成 */
const QUICK_TOPICS: { label: string; prompt: string; wordBank?: WordBank; cefr?: CefrLevel }[] = [
  { label: '四级词汇', prompt: '请出 5 道大学英语四级（CET-4）高频词汇题，涵盖释义选择和固定搭配。', wordBank: 'cet4', cefr: 'B2' },
  { label: '六级词汇', prompt: '请出 5 道大学英语六级（CET-6）高频词汇题，侧重近义词辨析和学术词汇。', wordBank: 'cet6', cefr: 'C1' },
  { label: '听力选义', prompt: '请出 5 道英语听力选义题，先听单词再选中文释义。', wordBank: 'cet4', cefr: 'B1' },
  { label: '日常口语', prompt: '请出 5 道日常英语口语表达题，场景包括问候、购物、点餐，侧重实用句型选择。' },
  { label: '时态语法', prompt: '请出 5 道英语时态语法题，涵盖一般现在时、过去时、现在完成时的用法辨析。' },
  { label: '介词搭配', prompt: '请出 5 道英语介词固定搭配题，如 depend on, interested in, good at 等常见考点。' },
  { label: '阅读理解', prompt: '请出 5 道简短英语阅读理解题，每题给一段 2-3 句的英文短文，考查句意理解。' },
]

export default function IndexPage() {
  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingText, setLoadingText] = useState('生成中...')
  const [generateImages, setGenerateImages] = useState(false)
  const [cefrLevel, setCefrLevel] = useState<CefrLevel | null>(null)
  const [user, setUser] = useState<UserBrief | null>(null)
  const [historyItems, setHistoryItems] = useState<QuizHistoryItem[]>([])
  const [hearts, setHearts] = useState(MAX_HEARTS)

  const [cleared, setCleared] = useState(0)
  const [isVip, setIsVip] = useState(false)
  const [dueTotal, setDueTotal] = useState(0)
  const [dueWords, setDueWords] = useState<ReviewItem[]>([])
  const [freezes, setFreezes] = useState(0)

  const loadData = useCallback(async () => {
    await waitForLogin()
    const cached = getCachedUser()
    if (cached) {
      setUser(cached)
      setIsVip(!!cached.is_vip)
      setFreezes(cached.streak_freezes || 0)
      if (cached.cefr_level) setCefrLevel(cached.cefr_level as CefrLevel)
    }
    setHearts(getHearts())
    setCleared(getStoredCleared())

    getProgress()
      .then((progress) => {
        applyServerHearts(progress.heart_count, progress.heart_date, progress.max_hearts)
        applyServerCleared(progress.daily_cleared)
        setHearts(progress.heart_count)
        setCleared(progress.daily_cleared)
        setIsVip(progress.is_vip)
        if (progress.streak_freezes != null) setFreezes(progress.streak_freezes)
        if (progress.cefr_level) setCefrLevel(progress.cefr_level as CefrLevel)
      })
      .catch(() => {})

    getDueReviews()
      .then((res) => {
        setDueTotal(res.total)
        setDueWords(res.items)
      })
      .catch(() => {})

    getQuizHistory(1, 20)
      .then((res) => setHistoryItems(res.items))
      .catch(() => {})
  }, [])

  useEffect(() => { loadData() }, [loadData])

  useDidShow(() => {
    const cached = getCachedUser()
    if (cached) {
      setUser(cached)
      setIsVip(!!cached.is_vip)
      setFreezes(cached.streak_freezes || 0)
      if (cached.cefr_level) setCefrLevel(cached.cefr_level as CefrLevel)
    }
    setHearts(getHearts())
    setCleared(getStoredCleared())
    getProgress()
      .then((progress) => {
        applyServerHearts(progress.heart_count, progress.heart_date, progress.max_hearts)
        applyServerCleared(progress.daily_cleared)
        setHearts(progress.heart_count)
        setCleared(progress.daily_cleared)
        setIsVip(progress.is_vip)
        if (progress.streak_freezes != null) setFreezes(progress.streak_freezes)
        if (progress.cefr_level) setCefrLevel(progress.cefr_level as CefrLevel)
      })
      .catch(() => {})
    getDueReviews()
      .then((res) => {
        setDueTotal(res.total)
        setDueWords(res.items)
      })
      .catch(() => {})
    getQuizHistory(1, 20)
      .then((res) => setHistoryItems(res.items))
      .catch(() => {})
  })

  const startQuiz = async (topic: string, wordBank?: WordBank, practice = false) => {
    const trimmed = topic.trim()
    if (!trimmed) {
      Taro.showToast({ title: '请输入学习内容', icon: 'none' })
      return
    }
    if (!practice && !hasHearts()) {
      Taro.showToast({ title: '爱心用完了，明天 0 点恢复', icon: 'none' })
      return
    }

    setLoading(true)
    setLoadingText('正在创建任务...')
    try {
      const { task_id } = await generateQuizAsync(
        trimmed,
        5,
        undefined,
        generateImages,
        cefrLevel,
        wordBank,
      )

      setLoadingText('AI 正在准备英语题目...')

      const quizData = await pollQuizTask(task_id, (status) => {
        if (status === 'running') setLoadingText('AI 正在生成题目...')
      })

      if (quizData.image_notice) {
        Taro.showToast({ title: quizData.image_notice, icon: 'none', duration: 3000 })
      }

      Taro.navigateTo({
        url: `/pages/quiz/index?practice=${practice ? '1' : '0'}&quizData=${encodeURIComponent(JSON.stringify(quizData))}`,
      })
    } catch (err: any) {
      Taro.showToast({ title: err.message || '生成失败，请稍后重试', icon: 'none' })
    } finally {
      setLoading(false)
      setLoadingText('生成中...')
    }
  }

  const handleReviewDue = () => {
    if (loading || dueWords.length === 0) return
    const words = dueWords.map((item) => item.word).join(', ')
    startQuiz(
      `请针对这些到期复习单词出 5 道英语词汇题，必须使用：${words}。题干英文，讲解含中文和例句。`,
      undefined,
      true,
    )
  }

  const handleGenerate = () => startQuiz(inputValue)

  const handleQuickTopic = (item: (typeof QUICK_TOPICS)[number]) => {
    setInputValue(item.prompt)
    if (item.cefr) setCefrLevel(item.cefr)
    startQuiz(item.prompt, item.wordBank)
  }

  const handleStartLevel = () => {
    if (loading) return
    const extraPractice = cleared >= LEVEL_COUNT
    const fallback = QUICK_TOPICS[0]
    const topic = inputValue.trim() || fallback.prompt
    if (!inputValue.trim()) {
      setInputValue(fallback.prompt)
      if (fallback.cefr) setCefrLevel(fallback.cefr)
    }
    startQuiz(topic, inputValue.trim() ? undefined : fallback.wordBank, extraPractice)
  }

  const handlePractice = () => {
    if (loading) return
    const fallback = QUICK_TOPICS[0]
    startQuiz(fallback.prompt, fallback.wordBank, true)
  }

  const handleLevelClick = (status: string) => {
    if (status === 'lock') {
      Taro.showToast({ title: '先通前面的关', icon: 'none' })
      return
    }
    handleStartLevel()
  }

  const streak = getStreak()
  const todayDone = cleared
  const levelNodes = getLevelNodes(todayDone, LEVEL_COUNT)
  const currentLevel = getCurrentLevel(todayDone, LEVEL_COUNT)

  return (
    <View className='index-page'>
      <View className='hud'>
        <View className='pill is-gold'>
          <Text>🔥 {streak || 0} 天连胜</Text>
        </View>
        <View className='pill'>
          <Text>⭐ {user?.total_xp ?? 0} XP</Text>
        </View>
        <View className='pill is-heart'>
          <Text>❤ {hearts}</Text>
        </View>
        {freezes > 0 && (
          <View className='pill is-gold'>
            <Text>🧊 {freezes}</Text>
          </View>
        )}
      </View>
      <View className='quest-card'>
        <View className='quest-row'>
          <Text>每日任务</Text>
          <Text>{Math.min(todayDone, 5)} / 5 关</Text>
        </View>
        <View className='quest-bar'>
          <View className='quest-fill' style={{ width: `${Math.min(todayDone, 5) * 20}%` }} />
        </View>
      </View>
      {dueTotal > 0 && (
        <View className='quest-card review-card' onClick={!loading ? handleReviewDue : undefined}>
          <View className='quest-row'>
            <Text>今日待复习</Text>
            <Text>{dueTotal} 词 · 不扣爱心</Text>
          </View>
          <Text className='hero-sub'>{dueWords.map((item) => item.word).slice(0, 6).join(' / ')}</Text>
        </View>
      )}
      {!user?.cefr_level && (
        <View
          className='quest-card review-card'
          onClick={() => Taro.navigateTo({ url: '/pages/placement/index' })}
        >
          <View className='quest-row'>
            <Text>CEFR 定级测试</Text>
            <Text>约 2 分钟</Text>
          </View>
          <Text className='hero-sub'>先测等级，再按适合你的难度闯关</Text>
        </View>
      )}
      <View className='quest-card practice-card' onClick={!loading ? handlePractice : undefined}>
        <View className='quest-row'>
          <Text>练习模式</Text>
          <Text>不扣爱心 · 词库出题</Text>
        </View>
        <Text className='hero-sub'>爱心用完也能刷词，对标多邻国练习场</Text>
      </View>

      <View className='hero-row'>
        <View className='mascot'><Text>🦉</Text></View>
        <View className='hero-copy'>
          <Text className='hero-title'>{todayDone >= LEVEL_COUNT ? '今日通关！' : '继续闯关！'}</Text>
          <Text className='hero-sub'>
            {hearts === 0 ? '爱心用完了，明天再来' : `今天再打 ${Math.max(0, LEVEL_COUNT - todayDone)} 关${isVip ? ' · VIP' : ''}`}
          </Text>
        </View>
      </View>

      <View className='level-path'>
        {levelNodes.map((node, i) => (
          <View key={node.id} className={`level-step ${i % 2 === 0 ? 'is-left' : 'is-right'}`}>
            {i > 0 && <View className='level-wire' />}
            <View className={`level-node is-${node.status}`} onClick={() => handleLevelClick(node.status)}>
              <Text>{node.status === 'lock' ? '🔒' : node.status === 'done' ? '✓' : node.id}</Text>
            </View>
          </View>
        ))}
      </View>
      <View
        className={`btn-primary start-level-btn ${loading ? 'is-disabled' : ''}`}
        onClick={!loading ? (hearts === 0 ? handlePractice : handleStartLevel) : undefined}
      >
        <Text>
          {hearts === 0
            ? '练习模式（不扣爱心）'
            : todayDone >= LEVEL_COUNT
              ? '再练一关'
              : `开始第 ${currentLevel} 关`}
        </Text>
      </View>

      <View className='toolbar'>
        <View className='hello-user'>
          {user?.avatar_url ? (
            <Image className='hello-avatar-img' src={user.avatar_url} mode='aspectFill' />
          ) : (
            <View className='hello-avatar'>
              <Text>{user?.nickname?.[0] || 'E'}</Text>
            </View>
          )}
          <Text className='hello-name'>Hello, {user?.nickname || 'Learner'}</Text>
        </View>
        <View className='coin-badge'>
          <Text className='coin-text'>{user?.total_xp ?? 0}</Text>
          <Text className='coin-icon'>⭐</Text>
        </View>
      </View>

      <Text className='page-title'>今天练什么英语？</Text>
      <Text className='page-subtitle'>先选 CEFR 等级，再点主题或自己输入</Text>

      <View className='cefr-row'>
        {CEFR_LEVELS.map((item) => (
          <View
            key={item.id}
            className={`cefr-chip ${cefrLevel === item.id ? 'is-active' : ''} ${loading ? 'is-disabled' : ''}`}
            onClick={!loading ? () => setCefrLevel((prev) => (prev === item.id ? null : item.id)) : undefined}
          >
            <Text className='cefr-id'>{item.id}</Text>
            <Text className='cefr-hint'>{item.hint}</Text>
          </View>
        ))}
      </View>

      <View className='quick-topics'>
        {QUICK_TOPICS.map((item) => (
          <View
            key={item.label}
            className={`quick-chip ${loading ? 'is-disabled' : ''}`}
            onClick={!loading ? () => handleQuickTopic(item) : undefined}
          >
            <Text>{item.label}</Text>
          </View>
        ))}
      </View>

      <View className='quick-input'>
        <View className='input-head'>
          <View className='input-label'>自定义学习内容</View>
          <View className='mini-mascot'>📚</View>
        </View>
        <Textarea
          className='input-area'
          placeholder={'例如：过去完成时的用法\n商务邮件常用表达\n雅思写作高频词汇\n上传教材后也可基于文档出题'}
          value={inputValue}
          onInput={(e) => setInputValue(e.detail.value)}
          maxlength={500}
          autoHeight
        />
        <View
          className={`image-toggle-row ${generateImages ? 'is-active' : ''}`}
          onClick={() => setGenerateImages((prev) => !prev)}
        >
          <View className='image-toggle-info'>
            <Text className='image-toggle-icon'>🖼️</Text>
            <Text className='image-toggle-label'>为单词/场景生成配图</Text>
          </View>
          <View className={`toggle-pill ${generateImages ? 'is-on' : ''}`}>
            <View className='toggle-knob' />
          </View>
        </View>
        <View className='input-actions'>
          <View
            className={`btn-primary generate-btn ${loading ? 'is-loading' : ''}`}
            onClick={!loading ? handleGenerate : undefined}
          >
            {loading ? (
              <Text>{loadingText}</Text>
            ) : (
              <>
                <Text className='btn-arrow'>→</Text>
                <Text>开始英语闯关</Text>
              </>
            )}
          </View>
        </View>
      </View>

      {historyItems.length > 0 && (
        <>
          <Text className='section-title'>最近练习</Text>
          <View className='cards-grid'>
            {historyItems.slice(0, 4).map((item) => (
              <View
                key={item.quiz_id}
                className='quiz-card'
                onClick={() => {
                  Taro.navigateTo({
                    url: `/pages/report/index?quizId=${item.quiz_id}`,
                  })
                }}
              >
                <View className='quiz-dot'>✓</View>
                <View className='quiz-body'>
                  <Text className='quiz-name'>{item.title}</Text>
                  <Text className='quiz-meta'>正确率：{Math.round(item.accuracy)}% · {item.question_count} 题</Text>
                </View>
              </View>
            ))}
          </View>
        </>
      )}

      <Text className='section-title'>💡 学习小贴士</Text>
      <View className='tip-list'>
        <View className='tip-item'>
          <Text className='tip-icon'>📖</Text>
          <Text className='tip-text'>答对会拉长复习间隔，答错的词明天会出现在「今日待复习」</Text>
        </View>
        <View className='tip-item'>
          <Text className='tip-icon'>🔤</Text>
          <Text className='tip-text'>答错别慌，看讲解里的例句加深记忆</Text>
        </View>
        <View className='tip-item'>
          <Text className='tip-icon'>📄</Text>
          <Text className='tip-text'>上传英语教材 PDF，可基于文档专属出题</Text>
        </View>
      </View>
    </View>
  )
}
