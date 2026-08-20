import { useCallback, useState } from 'react'
import { View, Text } from '@tarojs/components'
import Taro, { useDidShow, useRouter, useShareAppMessage } from '@tarojs/taro'
import { getCachedUser, getPkRoom, joinPkRoom } from '../../services/api'
import type { PkRoom } from '../../services/api'
import './index.scss'

export default function PkPage() {
  const router = useRouter()
  const roomId = router.params.roomId || ''
  const [room, setRoom] = useState<PkRoom | null>(null)
  const me = getCachedUser()

  const load = useCallback(async () => {
    if (!roomId) return
    try {
      const joined = await joinPkRoom(roomId)
      setRoom(joined)
    } catch {
      try {
        setRoom(await getPkRoom(roomId))
      } catch (err: any) {
        Taro.showToast({ title: err.message || '房间不存在', icon: 'none' })
      }
    }
  }, [roomId])

  useDidShow(() => { load() })
  useShareAppMessage(() => ({
    title: `来 PK「${room?.title || '英语闯关'}」`,
    path: `/pages/pk/index?roomId=${roomId}`,
  }))

  const startBattle = () => {
    if (!room?.questions?.length) return
    Taro.navigateTo({
      url: `/pages/quiz/index?pkRoomId=${room.room_id}&quizData=${encodeURIComponent(JSON.stringify({
        quiz_id: room.quiz_id,
        title: room.title,
        summary: '好友 PK',
        questions: room.questions,
      }))}`,
    })
  }

  const winnerText = () => {
    if (!room || room.status !== 'finished') return ''
    if (room.winner === 'draw') return '平手！'
    const iAmHost = me?.id === room.host_user_id
    if ((room.winner === 'host' && iAmHost) || (room.winner === 'guest' && !iAmHost)) return '你赢了！'
    return '对手赢了'
  }

  return (
    <View className='pk-page'>
      <Text className='title'>{room?.title || '好友 PK'}</Text>
      <Text className='status'>
        {room?.status === 'waiting' ? '等待好友加入，点右上角分享' : room?.status === 'finished' ? winnerText() : '双方到齐，可以开战'}
      </Text>
      <View className='vs-row'>
        <View className='player'>
          <Text className='label'>房主</Text>
          <Text className='score'>{room?.host_score ? `${Math.round(room.host_score.accuracy)}%` : '—'}</Text>
        </View>
        <Text className='vs'>VS</Text>
        <View className='player'>
          <Text className='label'>挑战者</Text>
          <Text className='score'>{room?.guest_score ? `${Math.round(room.guest_score.accuracy)}%` : '—'}</Text>
        </View>
      </View>
      {room?.status !== 'finished' && (
        <View className='btn-primary' onClick={startBattle}><Text>开始答题</Text></View>
      )}
      <View className='btn-secondary' onClick={() => Taro.showShareMenu({ withShareTicket: true })}>
        <Text>邀请好友</Text>
      </View>
    </View>
  )
}
