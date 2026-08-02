import type { ChatSession, ChatMessage, Artifact, AppSettings, HealthStatus } from '../types';

const API_BASE_URL = 'http://localhost:8080/api';

export const api = {
  async getHealth(): Promise<HealthStatus> {
    const res = await fetch(`${API_BASE_URL}/health`);
    if (!res.ok) throw new Error('Health check request failed');
    return res.json();
  },

  async getSessions(): Promise<ChatSession[]> {
    const res = await fetch(`${API_BASE_URL}/sessions`);
    if (!res.ok) throw new Error('Failed to fetch chat sessions');
    return res.json();
  },

  async createSession(title: string = 'New Chat'): Promise<ChatSession> {
    const res = await fetch(`${API_BASE_URL}/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    if (!res.ok) throw new Error('Failed to create new session');
    return res.json();
  },

  async renameSession(id: string, title: string): Promise<ChatSession> {
    const res = await fetch(`${API_BASE_URL}/sessions/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    if (!res.ok) throw new Error('Failed to rename session');
    return res.json();
  },

  async deleteSession(id: string): Promise<void> {
    const res = await fetch(`${API_BASE_URL}/sessions/${id}`, {
      method: 'DELETE',
    });
    if (!res.ok) throw new Error('Failed to delete session');
  },

  async getMessages(sessionId: string): Promise<ChatMessage[]> {
    const res = await fetch(`${API_BASE_URL}/sessions/${sessionId}/messages`);
    if (!res.ok) throw new Error('Failed to fetch messages');
    return res.json();
  },

  async getArtifacts(sessionId: string): Promise<Artifact[]> {
    const res = await fetch(`${API_BASE_URL}/sessions/${sessionId}/artifacts`);
    if (!res.ok) throw new Error('Failed to fetch artifacts');
    return res.json();
  },

  async getSettings(): Promise<AppSettings> {
    const res = await fetch(`${API_BASE_URL}/settings`);
    if (!res.ok) throw new Error('Failed to fetch settings');
    const settingsList = await res.json();
    const modelSetting = settingsList.find((s: any) => s.key === 'model');
    return {
      model: modelSetting ? modelSetting.value : 'gpt-4o',
    };
  },

  async updateModelSetting(model: string): Promise<void> {
    const res = await fetch(`${API_BASE_URL}/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ key: 'model', value: model }),
    });
    if (!res.ok) throw new Error('Failed to update active model');
  },

  async streamChat(
    sessionId: string,
    content: string,
    onToken: (token: string) => void,
    onRoute: (route: string) => void,
    onError: (err: any) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, content }),
      });

      if (!response.ok) {
        const errText = await response.text();
        throw new Error(errText || 'Chat service returned error');
      }

      if (!response.body) {
        throw new Error('No stream body received from chat service');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        
        // Keep the last partial line in the buffer
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith('data: ')) {
            const token = trimmed.slice(6);
            if (token.startsWith('__ROUTE__:')) {
              onRoute(token.slice(10).trim());
            } else {
              // Convert escaped newlines or handle tokens
              onToken(token);
            }
          }
        }
      }
      
      // Flush any remaining content in the buffer
      if (buffer.trim().startsWith('data: ')) {
        const token = buffer.trim().slice(6);
        if (!token.startsWith('__ROUTE__:')) {
          onToken(token);
        }
      }
    } catch (err) {
      onError(err);
    }
  }
};
