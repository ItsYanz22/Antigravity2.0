export interface Message {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  citations?: string[];
  created_at: string;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  messages: Message[];
}

export interface ToolStepEvent {
  step_type: 'plan' | 'reason' | 'tool_call_start' | 'tool_call_result' | 'confirmation_required' | 'final_response' | 'error';
  tool_name?: string;
  tool_args?: Record<string, any>;
  tool_result?: Record<string, any>;
  reasoning?: string;
  destructive?: boolean;
  confirmation_id?: string;
  citations?: string[];
}

export interface ClientConfigOverrides {
  provider?: 'ollama' | 'google_ai';
  google_ai_model?: string;
  google_ai_api_key?: string;
  ollama_base_url?: string;
  ollama_model?: string;
  offline_mode?: boolean;
}

const OVERRIDES_STORAGE_KEY = 'gemma_nexus_client_overrides';

export function getStoredOverrides(): ClientConfigOverrides | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(OVERRIDES_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveStoredOverrides(overrides: ClientConfigOverrides) {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(OVERRIDES_STORAGE_KEY, JSON.stringify(overrides));
  } catch {}
}

export const API_BASE = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/+$/, '');

export async function fetchHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/system/health`);
    if (!res.ok) return null;
    return await res.json();
  } catch (e) {
    return { status: 'unreachable', message: 'Can\'t reach Gemma Nexus backend server.' };
  }
}

export async function fetchHistory(): Promise<ChatSession[]> {
  try {
    const res = await fetch(`${API_BASE}/api/chat/history`);
    if (!res.ok) return [];
    return await res.json();
  } catch (e) {
    console.error('Failed to fetch history:', e);
    return [];
  }
}

export async function createNewChat(title?: string): Promise<ChatSession | null> {
  try {
    const res = await fetch(`${API_BASE}/api/chat/new`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: title || 'New Session' })
    });
    if (!res.ok) return null;
    return await res.json();
  } catch (e) {
    console.error('Failed to create chat:', e);
    return null;
  }
}

export async function deleteChatSession(chat_id: string): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/api/chat/${chat_id}`, {
      method: 'DELETE'
    });
    return res.ok;
  } catch (e) {
    console.error('Failed to delete session:', e);
    return false;
  }
}

export async function fetchSettings() {
  try {
    const res = await fetch(`${API_BASE}/api/settings`);
    if (!res.ok) return null;
    return await res.json();
  } catch (e) {
    console.error('Failed to fetch settings:', e);
    return null;
  }
}

export async function saveSettings(settingsData: any): Promise<{ ok: boolean; data?: any; error?: string }> {
  try {
    const res = await fetch(`${API_BASE}/api/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settingsData)
    });
    if (!res.ok) {
      let detail = `Server returned HTTP ${res.status}`;
      try {
        const body = await res.json();
        if (body?.detail) detail = body.detail;
      } catch {}
      return { ok: false, error: detail };
    }
    return { ok: true, data: await res.json() };
  } catch (e) {
    console.error('Failed to save settings:', e);
    return { ok: false, error: `Can't reach backend server at ${API_BASE}.` };
  }
}

export async function confirmAction(confirmation_id: string, approved: boolean) {
  const res = await fetch(`${API_BASE}/api/system/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirmation_id, approved })
  });
  return await res.json();
}

export async function uploadFile(file: File) {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/api/upload`, {
    method: 'POST',
    body: formData
  });
  return await res.json();
}

export function streamChatMessage(
  chat_id: string,
  message: string,
  onEvent: (event: ToolStepEvent) => void,
  onDone: () => void,
  overrides?: ClientConfigOverrides | null
) {
  const body: Record<string, any> = { chat_id, message };
  if (overrides) {
    if (overrides.provider) body.provider = overrides.provider;
    if (overrides.google_ai_model) body.google_ai_model = overrides.google_ai_model;
    if (overrides.google_ai_api_key) body.google_ai_api_key = overrides.google_ai_api_key;
    if (overrides.ollama_base_url) body.ollama_base_url = overrides.ollama_base_url;
    if (overrides.ollama_model) body.ollama_model = overrides.ollama_model;
    if (typeof overrides.offline_mode === 'boolean') body.offline_mode = overrides.offline_mode;
  }
  fetch(`${API_BASE}/api/chat/message`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  }).then(response => {
    if (!response.ok) {
      onEvent({
        step_type: 'error',
        reasoning: `Backend returned HTTP ${response.status} at ${API_BASE}/api/chat/message.`
      });
      onDone();
      return;
    }
    if (!response.body) {
      onDone();
      return;
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    function readChunk() {
      reader.read().then(({ done, value }) => {
        if (done) {
          onDone();
          return;
        }
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const block of lines) {
          if (!block.trim()) continue;
          const dataLine = block.match(/data:\s*(.+)/);
          const eventLine = block.match(/event:\s*(.+)/);

          if (dataLine) {
            try {
              const payload: ToolStepEvent = JSON.parse(dataLine[1]);
              if (eventLine && eventLine[1] === 'connection_failed') {
                payload.step_type = 'error';
              }
              onEvent(payload);
            } catch (err) {
              console.error('Error parsing SSE event data:', err);
            }
          }
        }
        readChunk();
      }).catch(err => {
        onEvent({
          step_type: 'error',
          reasoning: `Network Error: Backend server connection interrupted at ${API_BASE}`
        });
        onDone();
      });
    }
    readChunk();
  }).catch(err => {
    onEvent({
      step_type: 'error',
      reasoning: `Backend Offline: Can't connect to FastAPI backend at ${API_BASE}. Please make sure 'python main.py' is running in your backend terminal on port 8000.`
    });
    onDone();
  });
}
