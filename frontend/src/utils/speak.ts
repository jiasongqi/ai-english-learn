import Taro from '@tarojs/taro'

type RecognizeResult = { transcript: string; source: 'plugin' | 'web' | 'manual' }

export function recognizeEnglish(): Promise<RecognizeResult> {
  return new Promise((resolve, reject) => {
    const webSpeech = (globalThis as any).webkitSpeechRecognition || (globalThis as any).SpeechRecognition
    if (webSpeech) {
      const recognition = new webSpeech()
      recognition.lang = 'en-US'
      recognition.interimResults = false
      recognition.maxAlternatives = 1
      recognition.onresult = (event: any) => {
        const transcript = event.results?.[0]?.[0]?.transcript || ''
        resolve({ transcript, source: 'web' })
      }
      recognition.onerror = () => reject(new Error('没有听清，请再试一次'))
      recognition.start()
      return
    }

    try {
      const plugin = (Taro as any).requirePlugin?.('WechatSI')
      const manager = plugin?.getRecordRecognitionManager?.()
      if (manager) {
        manager.onStop = (res: { result?: string }) => {
          resolve({ transcript: res.result || '', source: 'plugin' })
        }
        manager.onError = () => reject(new Error('语音识别失败'))
        manager.start({ lang: 'en_US' })
        setTimeout(() => manager.stop(), 5000)
        return
      }
    } catch {
      // 插件未开通时走手动输入
    }
    reject(new Error('当前环境没有语音识别，请把你说的句子填进去'))
  })
}
