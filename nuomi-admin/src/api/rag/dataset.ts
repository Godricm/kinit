import request from '@/config/axios'

// ==================== 类型定义 ====================

export interface Dataset {
  id: number
  name: string
  description?: string
  indexing_technique?: string
  embedding_model?: string
  embedding_model_provider?: string
  permission: string
  data_source_type: string
  document_count: number
  word_count: number
  created_by: number
  create_datetime: string
  update_datetime: string
}

export interface DatasetDocument {
  id: number
  dataset_id: number
  name: string
  file_name: string
  file_type: string
  file_size: number
  file_url: string
  storage_type: string
  data_source_info?: Record<string, any>
  indexing_status: string
  error?: string
  word_count: number
  chunk_count: number
  created_by: number
  create_datetime: string
  update_datetime: string
}

export interface DatasetForm {
  name: string
  description?: string
  indexing_technique?: string
  embedding_model?: string
  embedding_model_provider?: string
  permission: string
  data_source_type: string
}

// ==================== 知识库 API ====================

export const getDatasetListApi = (params?: any) => {
  return request.get({ url: '/rag/datasets', params })
}

// 别名，兼容旧代码
export const getDatasetsApi = getDatasetListApi

export const getDatasetSimpleListApi = () => {
  return request.get({ url: '/rag/datasets/simple' })
}

export const getDatasetApi = (id: number, includeDocuments = false) => {
  return request.get({
    url: `/rag/datasets/${id}`,
    params: { include_documents: includeDocuments }
  })
}

export const createDatasetApi = (data: DatasetForm) => {
  return request.post({ url: '/rag/datasets', data })
}

export const updateDatasetApi = (id: number, data: Partial<DatasetForm>) => {
  return request.put({ url: `/rag/datasets/${id}`, data })
}

export const delDatasetApi = (ids: number[]) => {
  return request.delete({ url: '/rag/datasets', data: { ids } })
}

// ==================== 文档 API ====================

export const getDocumentListApi = (datasetId: number, params?: any) => {
  return request.get({ url: `/rag/datasets/${datasetId}/documents`, params })
}

export const getDocumentApi = (id: number) => {
  return request.get({ url: `/rag/documents/${id}` })
}

export const uploadDocumentApi = (datasetId: number, file: File) => {
  const formData = new FormData()
  formData.append('file', file)
  return request.post({
    url: `/rag/datasets/${datasetId}/documents/upload`,
    data: formData
    // 注意：不要手动设置 Content-Type，让浏览器自动设置（包括 boundary）
  })
}

export const delDocumentApi = (ids: number[]) => {
  return request.delete({ url: '/rag/documents', data: { ids } })
}

export const startIndexingApi = (docId: number) => {
  return request.post({ url: `/rag/documents/${docId}/start-indexing` })
}
