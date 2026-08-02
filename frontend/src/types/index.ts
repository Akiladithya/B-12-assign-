export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
}

export interface Artifact {
  id: string;
  identifier: string;
  type: 'html' | 'css' | 'markdown' | 'react';
  content: string;
  created_at: string;
}

export interface AppSettings {
  model: string;
}

export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'offline';
  database: string;
  vector_db: string;
  ollama: string;
}
