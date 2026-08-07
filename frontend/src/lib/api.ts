import { http } from '@/lib/http';

export const api = {
  get: <T>(path: string) => http.request<T>(path, { method: 'GET' }),
  post: <T>(path: string, body?: unknown) => http.request<T>(path, { method: 'POST', body }),
  put: <T>(path: string, body?: unknown) => http.request<T>(path, { method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown) => http.request<T>(path, { method: 'PATCH', body }),
  delete: <T>(path: string) => http.request<T>(path, { method: 'DELETE' }),
  stream: (path: string, body: unknown, authenticated = true) => http.stream(path, body, authenticated),
};

export type Me = { id: string; email: string };
export type Thread = { id: string; title: string };
export type Citation = {
  label: string; chunk_id: string; excerpt: string; ticker: string; company: string;
  filing_type: string; fiscal_year: number; source_url: string; page_number: number | null; section: string | null;
};
export type Message = { id: string; role: 'user' | 'assistant'; content: string; citations: Citation[] };

export const getMe = () => api.get<Me>('/me');
export const getThreads = () => api.get<Thread[]>('/threads');
export const createThread = () => api.post<Thread>('/threads');
export const renameThread = (threadId: string, title: string) => api.patch<Thread>(`/threads/${threadId}`, { title });
export const deleteThread = (threadId: string) => api.delete<void>(`/threads/${threadId}`);
export const getMessages = (threadId: string) => api.get<Message[]>(`/threads/${threadId}/messages`);

export type StreamEvent =
  | { type: 'status'; message: string }
  | { type: 'text-delta'; delta: string }
  | { type: 'citations'; message_id: string; citations: Citation[] }
  | { type: 'error'; status: number; detail: string }
  | { type: 'done' };

export async function streamChat(
  threadId: string,
  message: string,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const response = await api.stream(`/threads/${threadId}/chat`, { message });
  await consumeStream(response, onEvent);
}

export async function streamGuestChat(
  message: string,
  history: Message[],
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const response = await api.stream('/chat', {
    message,
    history: history.slice(-20).map((item) => ({ role: item.role, content: item.content })),
  }, false);
  await consumeStream(response, onEvent);
}

async function consumeStream(
  response: Response,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  if (!response.body) throw new Error('The backend returned an empty stream.');
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  while (true) {
    const { value, done } = await reader.read();
    buffer += value ?? '';
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';
    for (const line of lines) if (line.trim()) onEvent(JSON.parse(line) as StreamEvent);
    if (done) break;
  }
}
