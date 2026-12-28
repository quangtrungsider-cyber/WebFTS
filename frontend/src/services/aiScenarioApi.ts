import { AISettings, AIGenerateRequest, AIGenerateResponse, AIStatusResponse } from '../types/models';

const API_BASE = '/api';

export const aiScenarioApi = {
  getSettings: async (): Promise<{ aiGeneration: AISettings }> => {
    const res = await fetch(`${API_BASE}/settings/platform`);
    if (!res.ok) throw new Error('Failed to load AI settings');
    return res.json();
  },

  saveSettings: async (settings: Partial<AISettings>): Promise<void> => {
    const res = await fetch(`${API_BASE}/settings/platform`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ aiGeneration: settings }),
    });
    if (!res.ok) throw new Error('Failed to save AI settings');
  },

  getStatus: async (): Promise<AIStatusResponse> => {
    const res = await fetch(`${API_BASE}/settings/platform/ai-status`);
    if (!res.ok) throw new Error('Failed to fetch AI status');
    return res.json();
  },

  generate: async (payload: AIGenerateRequest): Promise<AIGenerateResponse> => {
    const res = await fetch(`${API_BASE}/scenarios/ai-generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({})) as {
        error?: string; ly_do?: string;
      };
      // `ly_do` trước `error`: khi bị chặn tần suất (429) thì `error` chỉ là
      // "Too Many Requests", còn `ly_do` mới nói rõ phải chờ bao lâu và vì sao.
      throw new Error(err.ly_do || err.error || 'AI generation failed');
    }
    return res.json();
  },
};
