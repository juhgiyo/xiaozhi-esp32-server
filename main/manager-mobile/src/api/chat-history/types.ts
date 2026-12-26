// Item of the chat session list
export interface ChatSession {
  sessionId: string
  createdAtTimestamp: number | string | null // Timestamp in milliseconds, sent by the backend as a string
  /** @deprecated Only sent by old servers, kept for compatibility. New code reads createdAtTimestamp */
  createdAt?: string | null
  chatCount: number
  title: string
}

// Chat session list response
export interface ChatSessionsResponse {
  total: number
  list: ChatSession[]
}

// Chat message
export interface ChatMessage {
  createdAtTimestamp: number | string | null // Timestamp in milliseconds, sent by the backend as a string
  /** @deprecated Only sent by old servers, kept for compatibility. New code reads createdAtTimestamp */
  createdAt?: string | null
  chatType: 1 | 2 | 3 // 1 is the user, 2 is the AI, 3 is a parameter description
  content: string
  audioId: string | null
  macAddress: string
}

// Content of a user message (needs to be parsed as JSON)
export interface UserMessageContent {
  speaker: string
  content: string
}

// Parameters for getting the chat sessions
export interface GetSessionsParams {
  page: number
  limit: number
}

// Audio playback
export interface AudioResponse {
  data: string // Audio download ID
}
