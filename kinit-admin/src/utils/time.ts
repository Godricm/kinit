/**
 * 时间处理工具函数
 */

/**
 * 格式化相对时间（如：2小时前、3天前）
 * @param date 日期对象或时间戳
 * @returns 相对时间字符串
 */
export function formatRelativeTime(date: Date | number | string): string {
  const now = new Date()
  const target = typeof date === 'string' || typeof date === 'number' ? new Date(date) : date

  const diff = now.getTime() - target.getTime()
  const seconds = Math.floor(diff / 1000)
  const minutes = Math.floor(seconds / 60)
  const hours = Math.floor(minutes / 60)
  const days = Math.floor(hours / 24)

  if (days > 0) {
    if (days > 30) {
      const months = Math.floor(days / 30)
      if (months > 12) {
        const years = Math.floor(months / 12)
        return `${years}年前`
      }
      return `${months}个月前`
    }
    return `${days}天前`
  }

  if (hours > 0) {
    return `${hours}小时前`
  }

  if (minutes > 0) {
    return `${minutes}分钟前`
  }

  return '刚刚'
}

/**
 * 格式化日期时间
 * @param date 日期对象或时间戳
 * @param format 格式（默认：YYYY-MM-DD HH:mm:ss）
 * @returns 格式化后的日期字符串
 */
export function formatDateTime(
  date: Date | number | string,
  format = 'YYYY-MM-DD HH:mm:ss'
): string {
  const d = typeof date === 'string' || typeof date === 'number' ? new Date(date) : date

  const year = d.getFullYear()
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  const seconds = String(d.getSeconds()).padStart(2, '0')

  return format
    .replace('YYYY', String(year))
    .replace('MM', month)
    .replace('DD', day)
    .replace('HH', hours)
    .replace('mm', minutes)
    .replace('ss', seconds)
}

/**
 * 格式化日期（只显示日期部分）
 * @param date 日期对象或时间戳
 * @returns 格式化后的日期字符串
 */
export function formatDate(date: Date | number | string): string {
  return formatDateTime(date, 'YYYY-MM-DD')
}

/**
 * 格式化时间（只显示时间部分）
 * @param date 日期对象或时间戳
 * @returns 格式化后的时间字符串
 */
export function formatTime(date: Date | number | string): string {
  return formatDateTime(date, 'HH:mm:ss')
}

