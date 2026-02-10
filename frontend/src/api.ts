import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

export interface JobStatus {
  job_id: string
  status: 'processing' | 'completed' | 'failed'
  pinecone_id?: string
  pdf_name?: string
  error?: string
  created_at: string
}

export interface PDFInfo {
  name: string
  pinecone_id: string
  created_at?: string
}

export interface ChatRequest {
  pinecone_id: string
  message: string
}

export interface ChatResponse {
  response: string
}

export const uploadPDF = async (file: File): Promise<{ job_id: string }> => {
  const formData = new FormData()
  formData.append('file', file)
  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

export const getJobStatus = async (jobId: string): Promise<JobStatus> => {
  const response = await api.get(`/job/${jobId}`)
  return response.data
}

export const sendChatMessage = async (
  pineconeId: string,
  message: string
): Promise<ChatResponse> => {
  const response = await api.post('/chat', {
    pinecone_id: pineconeId,
    message,
  })
  return response.data
}

export const listPDFs = async (): Promise<PDFInfo[]> => {
  const response = await api.get('/pdfs')
  return response.data
}
