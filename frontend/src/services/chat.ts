import client from '../api/client';

export interface ChatSource {
  document_id: string;
  filename: string;
  document_type: string;
}

export interface ChatResponse {
  answer: string;
  sources: ChatSource[];
}

export function queryDocuments(question: string): Promise<ChatResponse> {
  return client
    .post<ChatResponse>('/chat/query', { question })
    .then((response) => response.data);
}
