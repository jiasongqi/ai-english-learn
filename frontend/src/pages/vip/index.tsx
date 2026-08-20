import { useState } from 'react'
import { View, Text } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { createVipOrder, confirmDemoPay, getUserProfile, setCachedUser, getCachedUser } from '../../services/api'
import { applyServerHearts } from '../../utils/hearts'
import type { UserProfile } from '../../services/api'
import './index.scss'

export default function VipPage() {
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState(false)

  useDidShow(() => {
    getUserProfile().then((data) => {
      setProfile(data)
      setCachedUser({ ...(getCachedUser() as any), ...data })
      if (data.heart_count != null) applyServerHearts(data.heart_count, undefined, data.max_hearts)
    }).catch(() => {})
  })

  const handlePay = async () => {
    setLoading(true)
    try {
      const order = await createVipOrder()
      const confirmed = await Taro.showModal({
        title: '开通 VIP 30 天',
        content: `演示支付 ¥${order.amount_yuan}，确认后立即到账。配齐微信商户号后可改为真实收银台。`,
        confirmText: '确认支付',
      })
      if (!confirmed.confirm) {
        setLoading(false)
        return
      }
      const res = await confirmDemoPay(order.order_id)
      Taro.showToast({ title: `VIP 有效至 ${res.vip_until}`, icon: 'none' })
      const data = await getUserProfile()
      setProfile(data)
      setCachedUser({ ...(getCachedUser() as any), ...data })
    } catch (err: any) {
      Taro.showToast({ title: err.message || '开通失败', icon: 'none' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <View className='vip-page'>
      <Text className='crown'>👑</Text>
      <Text className='title'>{profile?.is_vip ? 'VIP 已开通' : '开通体验 VIP'}</Text>
      <Text className='sub'>
        {profile?.is_vip ? `有效期至 ${profile.vip_until}` : '先走演示支付，配齐商户号后再接微信收银台'}
      </Text>
      <View className='perk'><Text>❤ 爱心上限 8 颗，跨天回满</Text></View>
      <View className='perk'><Text>🧊 连胜冻结 2 个，漏打一天不断连胜</Text></View>
      <View className='perk'><Text>🏅 排行榜展示 VIP 身份</Text></View>
      <View className={`btn-primary ${loading ? 'is-loading' : ''}`} onClick={!loading ? handlePay : undefined}>
        <Text>{profile?.is_vip ? '再买 30 天' : '支付开通'}</Text>
      </View>
    </View>
  )
}
