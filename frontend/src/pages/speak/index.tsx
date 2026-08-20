import { useMemo, useState } from 'react'
import { View, Text, Textarea } from '@tarojs/components'
import Taro, { useRouter } from '@tarojs/taro'
import { pickPronounceText, playEnglish } from '../../utils/pronounce'
import { recognizeEnglish } from '../../utils/speak'
import { scoreSpeaking } from '../../services/api'
import './index.scss'

export default function SpeakPage() {
  const router = useRouter()
  const target = useMemo(() => decodeURIComponent(router.params.target || 'I have a dream.'), [router.params.target])
  const [transcript, setTranscript] = useState('')
  const [listening, setListening] = useState(false)
  const [result, setResult] = useState<{ score: number; grade: string } | null>(null)

  const handleListen = () => {
    const text = pickPronounceText(target, target)
    if (text) playEnglish(text, true)
  }

  const handleRecord = async () => {
    setListening(true)
    setResult(null)
    try {
      const res = await recognizeEnglish()
      setTranscript(res.transcript)
      if (res.transcript) {
        const scored = await scoreSpeaking(target, res.transcript)
        setResult(scored)
      }
    } catch (err: any) {
      Taro.showToast({ title: err.message || '识别失败', icon: 'none' })
    } finally {
      setListening(false)
    }
  }

  const handleScore = async () => {
    if (!transcript.trim()) {
      Taro.showToast({ title: '先跟读或填入你说的句子', icon: 'none' })
      return
    }
    try {
      const scored = await scoreSpeaking(target, transcript)
      setResult(scored)
    } catch (err: any) {
      Taro.showToast({ title: err.message || '评分失败', icon: 'none' })
    }
  }

  return (
    <View className='speak-page'>
      <Text className='eyebrow'>口语跟读</Text>
      <Text className='target'>{target}</Text>
      <View className='btn-row'>
        <View className='btn-secondary' onClick={handleListen}><Text>先听一遍</Text></View>
        <View className={`btn-primary ${listening ? 'is-loading' : ''}`} onClick={!listening ? handleRecord : undefined}>
          <Text>{listening ? '正在听…' : '开始跟读'}</Text>
        </View>
      </View>
      <Textarea
        className='transcript'
        value={transcript}
        placeholder='识别结果会显示在这里，也可以自己改'
        onInput={(e) => setTranscript(e.detail.value)}
      />
      <View className='btn-secondary' onClick={handleScore}><Text>提交评分</Text></View>
      {result && (
        <View className='score-card'>
          <Text className='grade'>{result.grade}</Text>
          <Text className='score'>{result.score} 分</Text>
          <Text className='hint'>S≥90 · A≥75 · B≥60</Text>
        </View>
      )}
    </View>
  )
}
