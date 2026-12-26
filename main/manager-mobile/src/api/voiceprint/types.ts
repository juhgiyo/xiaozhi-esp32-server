// Voiceprint response
export interface VoicePrint {
  id: string
  audioId: string
  sourceName: string
  introduce: string
  createDate: string
}

// Voice chat record
export interface ChatHistory {
  content: string
  audioId: string
}

// Data for creating a speaker
export interface CreateSpeakerData {
  agentId: string
  audioId: string
  sourceName: string
  introduce: string
}

// Generic response
export interface ApiResponse<T = any> {
  code: number
  msg: string
  data: T
}
