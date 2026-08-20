import Taro from '@tarojs/taro'

let audio: Taro.InnerAudioContext | null = null
let gestureUnlocked = false

/** 优先朗读题目核心单词；没有则从题干里挑一段英文。 */
export function pickPronounceText(stem: string, word?: string | null): string | null {
  if (word && /[A-Za-z]/.test(word)) {
    return word.trim()
  }
  const source = stem || ''
  const quoted = source.match(/[“"']([A-Za-z][A-Za-z\s'\-]{0,40})[”"']/)
  if (quoted?.[1]) {
    return quoted[1].trim()
  }
  const words = source.match(/[A-Za-z][A-Za-z'\-]{1,}/g)
  if (!words || words.length === 0) {
    return null
  }
  return [...words].sort((a, b) => b.length - a.length)[0]
}

export function markAudioGesture() {
  gestureUnlocked = true
}

export function canAutoplayAudio() {
  return Taro.getEnv() !== Taro.ENV_TYPE.WEB || gestureUnlocked
}

export function playEnglish(text: string, fromUser = false) {
  const word = text.trim()
  if (!word) return
  if (fromUser) {
    markAudioGesture()
  }
  if (!audio) {
    audio = Taro.createInnerAudioContext()
    audio.onError(() => {})
  }
  audio.stop()
  audio.src = `https://dict.youdao.com/dictvoice?audio=${encodeURIComponent(word)}&type=2`
  try {
    const result = audio.play() as unknown
    if (result && typeof (result as Promise<void>).catch === 'function') {
      ;(result as Promise<void>).catch(() => {
        // H5 autoplay policy: ignored until the user taps
      })
    }
  } catch {
    // Mini program / H5 play() may throw synchronously
  }
}
