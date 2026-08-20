import { useState } from 'react'
import { View, Text } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { getLeaderboard } from '../../services/api'
import type { LeaderboardItem } from '../../services/api'
import './index.scss'

export default function LeaderboardPage() {
  const [items, setItems] = useState<LeaderboardItem[]>([])

  useDidShow(() => {
    getLeaderboard()
      .then((res) => setItems(res.items))
      .catch((err) => Taro.showToast({ title: err.message || '加载失败', icon: 'none' }))
  })

  return (
    <View className='board-page'>
      <Text className='title'>全服排行榜</Text>
      <Text className='sub'>按累计 XP 排序</Text>
      {items.map((item) => (
        <View key={item.user_id} className={`row ${item.is_me ? 'is-me' : ''}`}>
          <Text className='rank'>{item.rank}</Text>
          <View className='meta'>
            <Text className='name'>{item.nickname}{item.is_me ? '（我）' : ''}</Text>
            <Text className='xp'>⭐ {item.total_xp} · 🔥 {item.streak_count} 天</Text>
          </View>
        </View>
      ))}
    </View>
  )
}
