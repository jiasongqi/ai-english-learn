export const LEVEL_COUNT = 5

export type LevelStatus = 'done' | 'now' | 'lock'

export interface LevelNode {
  id: number
  status: LevelStatus
}

export function getLevelNodes(cleared: number, total = LEVEL_COUNT): LevelNode[] {
  const done = Math.max(0, Math.min(total, cleared))
  return Array.from({ length: total }, (_, i) => {
    const id = i + 1
    let status: LevelStatus = 'lock'
    if (id <= done) status = 'done'
    else if (id === done + 1) status = 'now'
    return { id, status }
  })
}

export function getCurrentLevel(cleared: number, total = LEVEL_COUNT): number {
  if (cleared >= total) return total
  return Math.max(1, cleared + 1)
}
