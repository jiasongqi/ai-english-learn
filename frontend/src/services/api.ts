import Taro from '@tarojs/taro'

// 由 frontend/config/dev.ts、frontend/config/prod.ts 中的 defineConstants 按环境注入
declare const API_BASE_URL: string

const BASE_URL = API_BASE_URL

const TOKEN_KEY = 'token'
const USER_KEY = 'userInfo'

/* ---- 登录就绪机制：确保页面在登录完成后再请求需要鉴权的接口 ---- */
let _loginResolve: () => void
const _loginReady = new Promise<void>((resolve) => { _loginResolve = resolve })

/** 等待登录流程完成（无论成功或失败） */
export function waitForLogin(): Promise<void> { return _loginReady }

/** 标记登录流程已结束 */
export function resolveLogin() { _loginResolve() }

interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
}

/** 获取本地存储的 token */
export function getToken(): string {
  return Taro.getStorageSync(TOKEN_KEY) || ''
}

/** 保存 token */
export function setToken(token: string) {
  Taro.setStorageSync(TOKEN_KEY, token)
}

/** 清除 token */
export function clearToken() {
  Taro.removeStorageSync(TOKEN_KEY)
  Taro.removeStorageSync(USER_KEY)
}

/** 获取本地缓存的用户信息 */
export function getCachedUser(): UserBrief | null {
  const raw = Taro.getStorageSync(USER_KEY)
  return raw || null
}

/** 缓存用户信息 */
export function setCachedUser(user: UserBrief) {
  Taro.setStorageSync(USER_KEY, user)
}

export async function request<T = any>(
  url: string,
  options: {
    method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
    data?: any
    timeout?: number
  } = {},
): Promise<T> {
  const isAuthEndpoint =
    url.includes('/user/login') || url.includes('/user/demo-login')
  // Already-logged-in requests must not wait: app bootstrap itself calls
  // /user/profile, which would deadlock if it also awaited waitForLogin.
  if (!isAuthEndpoint && !getToken()) {
    await waitForLogin()
  }

  const { method = 'GET', data, timeout = 120000 } = options

  const header: Record<string, string> = {
    'Content-Type': 'application/json',
  }

  const token = getToken()
  if (token) {
    header['Authorization'] = `Bearer ${token}`
  }

  const res = await Taro.request({
    url: `${BASE_URL}${url}`,
    method,
    data,
    header,
    timeout,
  })

  const body = res.data as ApiResponse<T>

  // 401 未认证 — 清除本地凭证
  if (body.code === 4010) {
    clearToken()
    throw new Error('登录已过期，请重新进入小程序')
  }

  if (body.code !== 0) {
    throw new Error(body.message || '请求失败')
  }

  return body.data
}

/* ---- 核心业务 API ---- */

/** 生成题库（异步任务模式） */
export function generateQuizAsync(
  userInput: string,
  questionCount = 5,
  docId?: string,
  generateImages = false,
  cefrLevel?: string | null,
  wordBank?: 'cet4' | 'cet6' | null,
) {
  return request<{ task_id: string }>('/quiz/generate/async', {
    method: 'POST',
    data: {
      user_input: userInput,
      question_count: questionCount,
      difficulty: 'mixed',
      doc_id: docId,
      generate_images: generateImages,
      cefr_level: cefrLevel || undefined,
      word_bank: wordBank || undefined,
    },
  })
}

/** 查询出题任务状态 */
export function getQuizTaskStatus(taskId: string) {
  return request<QuizTaskStatus>(`/quiz/task/${taskId}`)
}

/** 轮询等待出题任务完成 */
export function pollQuizTask(
  taskId: string,
  onProgress?: (status: string) => void,
  intervalMs = 8000,
  maxAttempts = 100,
): Promise<QuizData> {
  return new Promise((resolve, reject) => {
    let attempts = 0
    const timer = setInterval(async () => {
      attempts++
      try {
        const res = await getQuizTaskStatus(taskId)
        onProgress?.(res.status)

        if (res.status === 'completed' && res.result) {
          clearInterval(timer)
          resolve(res.result)
        } else if (res.status === 'failed') {
          clearInterval(timer)
          reject(new Error(res.error_message || '题目生成失败'))
        } else if (attempts >= maxAttempts) {
          clearInterval(timer)
          reject(new Error('生成超时，请稍后重试'))
        }
      } catch (err) {
        clearInterval(timer)
        reject(err)
      }
    }, intervalMs)
  })
}

/** 生成题库（同步，保留兼容） */
export function generateQuiz(userInput: string, questionCount = 5, generateImages = false) {
  return request<QuizData>('/quiz/generate', {
    method: 'POST',
    data: {
      user_input: userInput,
      question_count: questionCount,
      difficulty: 'mixed',
      generate_images: generateImages,
    },
    timeout: 600000,
  })
}

/** 生成复盘报告 */
export function generateReport(params: {
  quiz_id: string
  topic: string
  questions: Question[]
  answer_records: AnswerRecord[]
}) {
  return request<ReportData>('/report/generate', {
    method: 'POST',
    data: params,
    timeout: 600000,
  })
}

/* ---- 用户 API ---- */

/** 微信登录 */
export function loginByCode(code: string) {
  return request<LoginResponse>('/user/login', {
    method: 'POST',
    data: { code },
  })
}

export function loginDemo(deviceId: string) {
  return request<LoginResponse>('/user/demo-login', {
    method: 'POST',
    data: { device_id: deviceId },
  })
}

/** 获取用户资料（含统计） */
export function getUserProfile() {
  return request<UserProfile>('/user/profile')
}

/** 更新用户资料 */
export function updateUserProfile(data: { nickname?: string; avatar_url?: string }) {
  return request<null>('/user/profile', {
    method: 'PUT',
    data,
  })
}

/** 获取闯关历史（分页） */
export function getQuizHistory(page = 1, pageSize = 10) {
  return request<QuizHistoryList>(`/user/quizzes?page=${page}&page_size=${pageSize}`)
}

/** 获取闯关详情 */
export function getQuizDetail(quizId: string) {
  return request<QuizDetailResponse>(`/user/quizzes/${quizId}`)
}

/** 获取错题本 */
export function getWrongQuestions(page = 1, pageSize = 20) {
  return request<WrongQuestionList>(`/user/wrong-questions?page=${page}&page_size=${pageSize}`)
}

/** 完成闯关后同步连胜 */
export function checkinStreak() {
  return request<{
    streak_count: number
    last_streak_date: string
    already_checked_in: boolean
  }>('/user/streak/checkin', { method: 'POST' })
}

export function getProgress() {
  return request<ProgressState>('/user/progress')
}

export function getDueReviews(limit = 8) {
  return request<{ items: ReviewItem[]; total: number }>(`/user/reviews/due?limit=${limit}`)
}

export function loseHeartRemote() {
  return request<ProgressState>('/user/progress/lose-heart', { method: 'POST' })
}

export function completeLevelRemote() {
  return request<ProgressState>('/user/progress/complete-level', { method: 'POST' })
}

export function activateVip() {
  return request<{ is_vip: boolean; vip_until: string; days: number; streak_freezes?: number }>(
    '/user/vip/activate',
    { method: 'POST' },
  )
}

export function startPlacement() {
  return request<QuizData>('/user/placement')
}

export function submitPlacement(questions: Question[], answerRecords: AnswerRecord[]) {
  return request<{
    cefr_level: string
    accuracy: number
    correct: number
    total: number
    hint: string
  }>('/user/placement/submit', {
    method: 'POST',
    data: { questions, answer_records: answerRecords },
  })
}

export function createVipOrder() {
  return request<{
    order_id: string
    amount_fen: number
    amount_yuan: string
    pay_mode: 'demo' | 'wechat'
    days: number
    wechat_configured: boolean
  }>('/user/pay/vip/order', { method: 'POST' })
}

export function confirmDemoPay(orderId: string) {
  return request<{ is_vip: boolean; vip_until: string; days: number; streak_freezes?: number }>(
    '/user/pay/vip/demo-confirm',
    { method: 'POST', data: { order_id: orderId } },
  )
}

export function scoreSpeaking(targetText: string, transcript: string) {
  return request<SpeakScore>('/speak/score', {
    method: 'POST',
    data: { target_text: targetText, transcript },
  })
}

export function getLeaderboard(limit = 20) {
  return request<{ items: LeaderboardItem[] }>(`/social/leaderboard?limit=${limit}`)
}

export function createPkRoom(quizId: string, title: string, questions: Question[]) {
  return request<PkRoom>('/pk/rooms', {
    method: 'POST',
    data: { quiz_id: quizId, title, questions },
  })
}

export function getPkRoom(roomId: string) {
  return request<PkRoom>(`/pk/rooms/${roomId}`)
}

export function joinPkRoom(roomId: string) {
  return request<PkRoom>(`/pk/rooms/${roomId}/join`, { method: 'POST' })
}

export function finishPkRoom(roomId: string, score: PkScore) {
  return request<PkRoom>(`/pk/rooms/${roomId}/finish`, {
    method: 'POST',
    data: score,
  })
}

/* ---- 知识库 API ---- */

/** 上传知识库文档（PDF/Word/Markdown/文本） */
export async function uploadKnowledgeDocument(filePath: string, fileName: string): Promise<KnowledgeUploadResponse> {
  await waitForLogin()
  const token = getToken()
  const header: Record<string, string> = {}
  if (token) {
    header['Authorization'] = `Bearer ${token}`
  }

  return new Promise((resolve, reject) => {
    Taro.uploadFile({
      url: `${BASE_URL}/knowledge/documents`,
      filePath,
      name: 'file',
      fileName,
      header,
      timeout: 120000,
      success: (res) => {
        try {
          const body = JSON.parse(res.data) as ApiResponse<KnowledgeUploadResponse>
          if (body.code === 4010) {
            clearToken()
            reject(new Error('登录已过期，请重新进入小程序'))
            return
          }
          if (body.code !== 0) {
            reject(new Error(body.message || '上传失败'))
            return
          }
          resolve(body.data)
        } catch (e) {
          reject(new Error('上传响应解析失败'))
        }
      },
      fail: (err) => reject(new Error(err.errMsg || '上传失败')),
    })
  })
}

/** 获取知识库文档列表 */
export function getKnowledgeDocuments() {
  return request<KnowledgeListResponse>('/knowledge/documents')
}

/** 查询知识库文档处理状态 */
export function getKnowledgeDocumentStatus(docId: string) {
  return request<KnowledgeDocumentStatus>(`/knowledge/documents/${docId}`)
}

/** 删除知识库文档 */
export function deleteKnowledgeDocument(docId: string) {
  return request<null>(`/knowledge/documents/${docId}`, {
    method: 'DELETE',
  })
}

/* ---- 类型定义 ---- */

export interface QuestionOption {
  key: string
  text: string
}

export interface Question {
  id: string
  type: 'single' | 'multiple' | 'judge'
  stem: string
  options: QuestionOption[]
  answer: string[]
  explanation: string
  knowledge_point: string
  difficulty: 'easy' | 'medium' | 'hard'
  word?: string | null
  image_url?: string | null
  listen?: boolean
}

export interface QuizData {
  quiz_id: string
  title: string
  summary: string
  questions: Question[]
  image_notice?: string | null
}

export interface QuizTaskStatus {
  task_id: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  result: QuizData | null
  error_message: string | null
}

export interface AnswerRecord {
  question_id: string
  selected_answers: string[]
  is_correct: boolean
  duration_ms: number
}

export interface ReportData {
  accuracy: number
  mastered_points: string[]
  weak_points: string[]
  three_line_summary: string[]
  advice: string[]
    share_quote: string
    xp_gain?: number
    max_combo?: number
}

export interface UserBrief {
  id: number
  nickname: string
  avatar_url: string
  total_xp: number
  streak_count?: number
  last_streak_date?: string | null
  heart_count?: number
  daily_cleared?: number
  max_hearts?: number
  is_vip?: boolean
  vip_until?: string | null
  streak_freezes?: number
  cefr_level?: string | null
}

export interface LoginResponse {
  token: string
  user: UserBrief
}

export interface UserProfile {
  id: number
  nickname: string
  avatar_url: string
  total_xp: number
  quiz_count: number
  correct_count: number
  average_accuracy: number
  streak_count?: number
  last_streak_date?: string | null
  heart_count?: number
  daily_cleared?: number
  max_hearts?: number
  is_vip?: boolean
  vip_until?: string | null
  streak_freezes?: number
  cefr_level?: string | null
}

export interface ProgressState {
  heart_count: number
  heart_date: string
  daily_cleared: number
  daily_cleared_date: string
  max_hearts: number
  is_vip: boolean
  vip_until: string | null
  streak_freezes?: number
  cefr_level?: string | null
  freeze_granted?: boolean
}

export interface ReviewItem {
  word: string
  next_review_date: string
  repetitions: number
  lapses: number
}

export interface SpeakScore {
  score: number
  grade: string
  target_text: string
  transcript: string
}

export interface LeaderboardItem {
  rank: number
  user_id: number
  nickname: string
  avatar_url: string
  total_xp: number
  streak_count: number
  is_me: boolean
}

export interface PkScore {
  correct_count: number
  total: number
  accuracy: number
  duration_ms: number
}

export interface PkRoom {
  room_id: string
  quiz_id: string
  title: string
  questions: Question[]
  host_user_id: number
  guest_user_id?: number | null
  host_score?: PkScore | null
  guest_score?: PkScore | null
  status: 'waiting' | 'playing' | 'finished'
  winner?: 'host' | 'guest' | 'draw' | null
}

export interface QuizHistoryItem {
  quiz_id: string
  title: string
  accuracy: number
  question_count: number
  created_at: string
}

export interface QuizHistoryList {
  items: QuizHistoryItem[]
  total: number
  page: number
  page_size: number
}

export interface QuizDetailResponse {
  quiz_id: string
  title: string
  summary: string
  user_input?: string
  questions: Question[]
  answer_records?: AnswerRecord[]
  report?: ReportData
  created_at: string
}

export interface WrongQuestionItem {
  quiz_id: string
  quiz_title: string
  created_at: string
  question_id: string
  stem: string
  options: QuestionOption[]
  correct_answer: string[]
  selected_answers: string[]
  explanation: string
  knowledge_point: string
  word?: string
}

export interface WrongQuestionList {
  items: WrongQuestionItem[]
  total: number
  page: number
  page_size: number
}

/* ---- 知识库类型定义 ---- */

export type KnowledgeDocumentStatusEnum = 'processing' | 'ready' | 'failed'

export interface KnowledgeUploadResponse {
  doc_id: string
  file_name: string
  status: KnowledgeDocumentStatusEnum
}

export interface KnowledgeDocumentItem {
  doc_id: string
  file_name: string
  file_type: string
  file_size: number
  status: KnowledgeDocumentStatusEnum
  chunk_count: number
  error_message: string | null
  created_at: string
}

export interface KnowledgeListResponse {
  items: KnowledgeDocumentItem[]
}

export interface KnowledgeDocumentStatus {
  doc_id: string
  file_name: string
  status: KnowledgeDocumentStatusEnum
  chunk_count: number
  error_message: string | null
}
