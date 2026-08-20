import Taro from '@tarojs/taro'

export interface PosterPayload {
  title: string
  accuracy: number
  quote: string
  xp?: number | null
}

export function wrapTextByWidth(
  text: string,
  maxWidth: number,
  measure: (value: string) => number,
): string[] {
  const source = (text || '').trim() || '今天我又闯过一个英语关卡！'
  const lines: string[] = []
  let current = ''
  for (const char of source) {
    const next = current + char
    if (current && measure(next) > maxWidth) {
      lines.push(current)
      current = char
    } else {
      current = next
    }
  }
  if (current) lines.push(current)
  return lines.slice(0, 4)
}

function fillRoundRect(
  ctx: any,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
  color: string,
) {
  ctx.beginPath()
  if (typeof ctx.roundRect === 'function') {
    ctx.roundRect(x, y, w, h, r)
  } else {
    ctx.moveTo(x + r, y)
    ctx.arcTo(x + w, y, x + w, y + h, r)
    ctx.arcTo(x + w, y + h, x, y + h, r)
    ctx.arcTo(x, y + h, x, y, r)
    ctx.arcTo(x, y, x + w, y, r)
    ctx.closePath()
  }
  ctx.fillStyle = color
  ctx.fill()
}

export function drawSharePoster(canvasId: string, payload: PosterPayload): Promise<string> {
  return new Promise((resolve, reject) => {
    const query = Taro.createSelectorQuery()
    const page = Taro.getCurrentInstance()?.page
    if (page) {
      query.in(page as any)
    }

    query
      .select(`#${canvasId}`)
      .fields({ node: true, size: true })
      .exec((res) => {
        const canvas = res?.[0]?.node
        if (!canvas) {
          reject(new Error('海报画布未就绪，请稍后重试'))
          return
        }

        const width = 375
        const height = 500
        const dpr = Taro.getSystemInfoSync().pixelRatio || 2
        canvas.width = width * dpr
        canvas.height = height * dpr
        const ctx = canvas.getContext('2d')
        ctx.scale(dpr, dpr)

        const gradient = ctx.createLinearGradient(0, 0, 0, height)
        gradient.addColorStop(0, '#1b3b22')
        gradient.addColorStop(1, '#5aad6a')
        ctx.fillStyle = gradient
        ctx.fillRect(0, 0, width, height)

        fillRoundRect(ctx, 24, 36, 327, 428, 24, '#ffffff')

        ctx.fillStyle = '#3f8f50'
        ctx.font = 'bold 16px sans-serif'
        ctx.fillText('AI 英语闯关', 44, 72)

        ctx.fillStyle = '#163b1f'
        ctx.font = 'bold 22px sans-serif'
        const title = (payload.title || '英语闯关').slice(0, 16)
        ctx.fillText(title, 44, 108)

        ctx.fillStyle = '#3f8f50'
        ctx.font = 'bold 56px sans-serif'
        ctx.fillText(`${Math.round(payload.accuracy)}%`, 44, 180)

        ctx.fillStyle = '#718096'
        ctx.font = '16px sans-serif'
        ctx.fillText('本次正确率', 44, 208)

        if (payload.xp != null) {
          fillRoundRect(ctx, 230, 148, 96, 36, 18, '#e8f7eb')
          ctx.fillStyle = '#3f8f50'
          ctx.font = 'bold 14px sans-serif'
          ctx.fillText(`+${payload.xp} XP`, 244, 171)
        }

        ctx.fillStyle = '#4a5568'
        ctx.font = '16px sans-serif'
        const lines = wrapTextByWidth(payload.quote, 270, (value) => ctx.measureText(value).width)
        lines.forEach((line, index) => {
          ctx.fillText(line, 44, 260 + index * 28)
        })

        ctx.fillStyle = '#a0aec0'
        ctx.font = '13px sans-serif'
        ctx.fillText('长按图片可保存或发给好友', 44, 430)

        Taro.canvasToTempFilePath({
          canvas,
          fileType: 'png',
          destWidth: width * 2,
          destHeight: height * 2,
          success: (result) => resolve(result.tempFilePath),
          fail: (err) => reject(new Error(err.errMsg || '导出海报失败')),
        })
      })
  })
}
