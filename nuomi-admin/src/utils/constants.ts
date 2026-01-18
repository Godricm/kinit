/**
 * 常量定义
 */

// Element Plus Tag 类型
export type ElTagType = 'success' | 'warning' | 'info' | 'primary' | 'danger'

/**
 * 索引技术类型
 */
export const INDEXING_TECHNIQUE = {
  HIGH_QUALITY: 'high_quality',
  ECONOMY: 'economy'
} as const

/**
 * 索引技术文本映射
 */
export const INDEXING_TECHNIQUE_TEXT: Record<string, string> = {
  [INDEXING_TECHNIQUE.HIGH_QUALITY]: '高质量',
  [INDEXING_TECHNIQUE.ECONOMY]: '经济型'
}

/**
 * 索引技术标签类型映射
 */
export const INDEXING_TECHNIQUE_TAG_TYPE: Record<string, ElTagType> = {
  [INDEXING_TECHNIQUE.HIGH_QUALITY]: 'success',
  [INDEXING_TECHNIQUE.ECONOMY]: 'info'
}

/**
 * 文档索引状态
 */
export const INDEXING_STATUS = {
  WAITING: 'waiting',
  INDEXING: 'indexing',
  INDEXED: 'indexed',
  ERROR: 'error'
} as const

/**
 * 索引状态文本映射
 */
export const INDEXING_STATUS_TEXT: Record<string, string> = {
  [INDEXING_STATUS.WAITING]: '等待中',
  [INDEXING_STATUS.INDEXING]: '索引中',
  [INDEXING_STATUS.INDEXED]: '已完成',
  [INDEXING_STATUS.ERROR]: '失败'
}

/**
 * 索引状态标签类型映射
 */
export const INDEXING_STATUS_TAG_TYPE: Record<string, ElTagType> = {
  [INDEXING_STATUS.WAITING]: 'info',
  [INDEXING_STATUS.INDEXING]: 'warning',
  [INDEXING_STATUS.INDEXED]: 'success',
  [INDEXING_STATUS.ERROR]: 'danger'
}

/**
 * 文件类型
 */
export const FILE_TYPE = {
  PDF: 'pdf',
  DOCX: 'docx',
  DOC: 'doc',
  TXT: 'txt',
  MD: 'md'
} as const

/**
 * 文件类型标签类型映射
 */
export const FILE_TYPE_TAG_TYPE: Record<string, ElTagType> = {
  [FILE_TYPE.PDF]: 'danger',
  [FILE_TYPE.DOCX]: 'primary',
  [FILE_TYPE.DOC]: 'primary',
  [FILE_TYPE.TXT]: 'info',
  [FILE_TYPE.MD]: 'success'
}

/**
 * 权限模式
 */
export const PERMISSION = {
  ONLY_ME: 'only_me',
  ALL_TEAM: 'all_team',
  PARTIAL: 'partial'
} as const

/**
 * 权限文本映射
 */
export const PERMISSION_TEXT: Record<string, string> = {
  [PERMISSION.ONLY_ME]: '仅自己',
  [PERMISSION.ALL_TEAM]: '团队全部',
  [PERMISSION.PARTIAL]: '部分团队'
}

/**
 * 权限标签类型映射
 */
export const PERMISSION_TAG_TYPE: Record<string, ElTagType> = {
  [PERMISSION.ONLY_ME]: 'info',
  [PERMISSION.ALL_TEAM]: 'success',
  [PERMISSION.PARTIAL]: 'warning'
}
