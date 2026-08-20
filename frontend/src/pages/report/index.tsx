import { useState, useEffect, useMemo, useRef } from 'react'
import { View, Text, Image, Canvas } from '@tarojs/components'
import Taro, { useRouter } from '@tarojs/taro'
import { generateReport, getQuizDetail, getCachedUser, setCachedUser, checkinStreak, completeLevelRemote, createPkRoom } from '../../services/api'
import { bumpStreak, applyServerStreak } from '../../utils/streak'
import { applyServerHearts, applyServerCleared } from '../../utils/hearts'
import { drawSharePoster } from '../../utils/poster'
import type { QuizData, AnswerRecord, ReportData } from '../../services/api'
import './index.scss'

/** Bug 14: 根据正确率返回不同的评价话术 */
function getHeadingByAccuracy(acc: number): string {
  if (acc >= 100) return '🎉 满分通关，太厉害了！'
  if (acc >= 80) return '💪 表现优秀，继续保持！'
  if (acc >= 60) return '👍 你这局学得很稳'
  if (acc >= 40) return '📚 有进步空间，加油！'
  return '🌱 别灰心，下次会更好！'
}

const COACH_TIPS = [
  '先看正确率和错题，教练点评马上写好。',
  '答错的词会进入间隔复习，明天首页还能再练。',
  '连对会加 XP；练习模式不扣爱心。',
  '好的记忆不是当天刷爆，而是隔几天再见一次。',
  '正在把这局对错对照到具体单词和知识点…',
]

function computeLocalXp(records: AnswerRecord[]): number {
  const correct = records.filter((record) => record.is_correct).length
  let combo = 0
  let best = 0
  records.forEach((record) => {
    if (record.is_correct) {
      combo += 1
      if (combo > best) best = combo
    } else {
      combo = 0
    }
  })
  const bonus = best >= 5 ? 5 : best >= 3 ? 3 : 0
  return 10 + correct * 2 + bonus
}

export default function ReportPage() {
  const router = useRouter()

  // 路径 A：从闯关页传入完整数据
  const fromQuiz = useMemo(() => {
    try {
      const qd = router.params.quizData
        ? JSON.parse(decodeURIComponent(router.params.quizData))
        : null
      const ar = router.params.answerRecords
        ? JSON.parse(decodeURIComponent(router.params.answerRecords))
        : []
      return { quizData: qd as QuizData | null, answerRecords: ar as AnswerRecord[] }
    } catch {
      return { quizData: null, answerRecords: [] }
    }
  }, [router.params])

  // 路径 B：从历史记录进入（只有 quizId）
  const quizIdFromHistory = router.params.quizId || ''

  const [quizData, setQuizData] = useState<QuizData | null>(fromQuiz.quizData)
  const [answerRecords, setAnswerRecords] = useState<AnswerRecord[]>(fromQuiz.answerRecords)
  const [report, setReport] = useState<ReportData | null>(null)
  const [loading, setLoading] = useState(!fromQuiz.quizData && !!quizIdFromHistory)
  const [aiLoading, setAiLoading] = useState(!!fromQuiz.quizData)
  const [tipIndex, setTipIndex] = useState(0)
  const [xpGain, setXpGain] = useState<number | null>(
    fromQuiz.quizData ? computeLocalXp(fromQuiz.answerRecords) : null,
  )
  const loadedRef = useRef(false)

  // 本地计算基础统计
  const localAccuracy = useMemo(() => {
    if (answerRecords.length === 0) return 0
    const correct = answerRecords.filter((r) => r.is_correct).length
    return Math.round((correct / answerRecords.length) * 100)
  }, [answerRecords])

  useEffect(() => {
    if (!aiLoading) return undefined
    const timer = setInterval(() => {
      setTipIndex((prev) => (prev + 1) % COACH_TIPS.length)
    }, 2400)
    return () => clearInterval(timer)
  }, [aiLoading])

  useEffect(() => {
    // 防止重复加载（Bug 17 修复）
    if (loadedRef.current) return
    loadedRef.current = true

    // 路径 B：从历史进入，通过 API 获取所有数据
    if (quizIdFromHistory && !fromQuiz.quizData) {
      getQuizDetail(quizIdFromHistory)
        .then((detail) => {
          setQuizData({
            quiz_id: detail.quiz_id,
            title: detail.title,
            summary: detail.summary,
            questions: detail.questions as any,
          })
          if (detail.answer_records) setAnswerRecords(detail.answer_records)
          if (detail.report) setReport(detail.report as any)
        })
        .catch(() => {})
        .finally(() => {
          setLoading(false)
          setAiLoading(false)
        })
      return
    }

    // 路径 A：从闯关页进入，成绩立刻可见，点评后台生成
    if (!fromQuiz.quizData) {
      setLoading(false)
      setAiLoading(false)
      return
    }

    const persistProgress = async () => {
      try {
        const streak = await checkinStreak()
        applyServerStreak(streak.streak_count, streak.last_streak_date)
      } catch {
        bumpStreak()
      }
      try {
        const progress = await completeLevelRemote()
        applyServerHearts(progress.heart_count, progress.heart_date, progress.max_hearts)
        applyServerCleared(progress.daily_cleared)
      } catch {
        // 本地关卡进度仍可用
      }
    }

    const fetchReport = async () => {
      const progressPromise = persistProgress()
      try {
        const data = await generateReport({
          quiz_id: fromQuiz.quizData!.quiz_id,
          topic: fromQuiz.quizData!.title,
          questions: fromQuiz.quizData!.questions,
          answer_records: fromQuiz.answerRecords,
        })
        setReport(data)

        const gained = data.xp_gain ?? computeLocalXp(fromQuiz.answerRecords)
        setXpGain(gained)
        const cached = getCachedUser()
        if (cached) {
          cached.total_xp += gained
          setCachedUser(cached)
        }
      } catch {
        setReport(null)
      } finally {
        await progressPromise
        setAiLoading(false)
        setLoading(false)
      }
    }

    fetchReport()
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const accuracy = report?.accuracy ?? localAccuracy
  const correctCount = answerRecords.filter((r) => r.is_correct).length
  const wrongCount = answerRecords.filter((r) => !r.is_correct).length

  const handleGoHome = () => {
    Taro.switchTab({ url: '/pages/index/index' })
  }

  const handleInvitePk = () => {
    if (!quizData?.questions?.length) {
      Taro.showToast({ title: '没有可对战的题目', icon: 'none' })
      return
    }
    createPkRoom(quizData.quiz_id, quizData.title, quizData.questions)
      .then((room) => {
        Taro.navigateTo({ url: `/pages/pk/index?roomId=${room.room_id}` })
      })
      .catch((err: any) => {
        Taro.showToast({ title: err.message || '创建对战失败', icon: 'none' })
      })
  }

  const handleGeneratePoster = async () => {
    Taro.showLoading({ title: '生成海报中', mask: true })
    try {
      const filePath = await drawSharePoster('posterCanvas', {
        title: quizData?.title || '英语闯关',
        accuracy,
        quote: report?.share_quote || '今天我又闯过一个英语知识关卡！',
        xp: xpGain,
      })
      Taro.hideLoading()
      await Taro.previewImage({ current: filePath, urls: [filePath] })
      try {
        await Taro.saveImageToPhotosAlbum({ filePath })
        Taro.showToast({ title: '已保存到相册', icon: 'success' })
      } catch {
        // 用户拒绝授权时，仍可在预览里长按保存
      }
    } catch (err: any) {
      Taro.hideLoading()
      Taro.showToast({ title: err?.message || '海报生成失败', icon: 'none' })
    }
  }

  if (loading) {
    return (
      <View className='report-page'>
        <View className='loading-state'>
          <Text>正在打开报告...</Text>
        </View>
      </View>
    )
  }

  return (
    <View className='report-page'>
      {/* 顶部栏 */}
      <View className='report-toolbar'>
        <Text className='toolbar-title'>{quizData?.title || '闯关报告'}</Text>
        {xpGain !== null && (
          <View className='xp-badge'>
            <Text className='xp-text'>+{xpGain} XP</Text>
          </View>
        )}
      </View>

      {/* 主标题 — Bug 14: 根据正确率动态评价 */}
      <Text className='report-heading'>{getHeadingByAccuracy(accuracy)}</Text>
      <Text className='report-subtitle'>先看结果，再看错因，最后给你下一步建议。</Text>

      {/* 标签 — Bug 16: 绿色表示掌握度，红色表示错题 */}
      <View className='tag-row'>
        <View className='tag tag-green'>
          <Text>✅ 答对 {correctCount} 题</Text>
        </View>
        <View className='tag tag-red'>
          <Text>❌ 答错 {wrongCount} 题</Text>
        </View>
      </View>

      {/* 掌握度卡片：成绩立刻展示，不等 AI */}
      <View className='note-card'>
        <Text className='card-title'>🕐 掌握度</Text>
        <View className='mastery-row'>
          <View className='mastery-ring'>
            <View
              className='ring-outer-large'
              style={{
                background: `conic-gradient(#ff7a2f 0 ${accuracy}%, #ece7de ${accuracy}% 100%)`,
              }}
            >
              <View className='ring-inner-large'>
                <Text className='ring-value'>{accuracy}%</Text>
              </View>
            </View>
          </View>
          <View className='mastery-detail'>
            <Text className='mastery-desc'>
              {report?.three_line_summary?.[0] ||
                `本次答对 ${correctCount} 题，正确率 ${accuracy}%`}
            </Text>
            <View className='mastery-bar'>
              <View className='mastery-fill' style={{ width: `${accuracy}%` }} />
            </View>
          </View>
        </View>
      </View>

      {aiLoading && (
        <View className='note-card coach-wait'>
          <Text className='card-title'>🧑‍🏫 AI 教练点评</Text>
          <View className='coach-dots'>
            <View className='coach-dot' />
            <View className='coach-dot' />
            <View className='coach-dot' />
          </View>
          <Text className='coach-tip'>{COACH_TIPS[tipIndex]}</Text>
          <Text className='coach-hint'>你可以先往下看题目回顾，点评好了会自动补上。</Text>
        </View>
      )}

      {/* 薄弱知识点 */}
      {report?.weak_points && report.weak_points.length > 0 && (
        <View className='note-card'>
          <Text className='card-title'>⚠ 最该补的 {report.weak_points.length} 点</Text>
          <View className='weak-list'>
            {report.weak_points.map((point, i) => (
              <Text key={i} className='weak-item'>
                {i + 1}. {point}
              </Text>
            ))}
          </View>
        </View>
      )}

      {/* 知识总结 */}
      {report?.three_line_summary && (
        <View className='note-card'>
          <Text className='card-title'>📝 知识总结</Text>
          <View className='summary-list'>
            {report.three_line_summary.map((line, i) => (
              <Text key={i} className='summary-item'>
                {line}
              </Text>
            ))}
          </View>
        </View>
      )}

      {/* 建议 */}
      {report?.advice && report.advice.length > 0 && (
        <View className='note-card'>
          <Text className='card-title'>💡 建议</Text>
          <View className='advice-list'>
            {report.advice.map((item, i) => (
              <Text key={i} className='advice-item'>
                • {item}
              </Text>
            ))}
          </View>
        </View>
      )}

      {/* 分享海报 */}
      <View className='sticker-card'>
        <Text className='card-title'>🔗 分享海报</Text>
        <View className='poster-preview'>
          <Text className='poster-quote'>
            {report?.share_quote || (aiLoading ? '点评写好后会出现一句可分享的金句。' : '今天我又闯过一个知识关卡！')}
          </Text>
          <View className='poster-qr' />
        </View>
      </View>

      {/* 题目回顾（含 AI 配图，历史回看时也可查看） */}
      {quizData?.questions && quizData.questions.length > 0 && (
        <View className='note-card'>
          <Text className='card-title'>📖 题目回顾</Text>
          <View className='review-list'>
            {quizData.questions.map((q, i) => {
              const record = answerRecords.find((r) => r.question_id === q.id)
              return (
                <View key={q.id} className='review-item'>
                  <Text className='review-stem'>
                    {i + 1}. {q.stem}
                  </Text>
                  {q.image_url && (
                    <Image className='review-image' src={q.image_url} mode='aspectFit' />
                  )}
                  {record && (
                    <Text className={`review-result ${record.is_correct ? 'is-correct' : 'is-wrong'}`}>
                      {record.is_correct ? '✓ 答对了' : '✗ 答错了'}
                    </Text>
                  )}
                  <Text className='review-explanation'>{q.explanation}</Text>
                </View>
              )
            })}
          </View>
        </View>
      )}

      {/* 底部按钮 */}
      <View className='bottom-actions'>
        <View className='btn-primary action-btn' onClick={handleGoHome}>
          <Text>再来一组</Text>
        </View>
        <View className='btn-secondary action-btn' onClick={handleInvitePk}>
          <Text>邀请 PK</Text>
        </View>
        <View className='btn-secondary action-btn' onClick={handleGeneratePoster}>
          <Text>生成海报</Text>
        </View>
      </View>

      <Canvas
        type='2d'
        id='posterCanvas'
        canvasId='posterCanvas'
        className='poster-canvas'
        style={{ width: '375px', height: '500px' }}
      />
    </View>
  )
}
