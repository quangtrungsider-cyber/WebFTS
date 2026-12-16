const API_BASE = '/api';

export interface ScenarioFile {
  fileName: string;
  baseName: string;
  displayName: string;
  sizeBytes: number;
  updatedAt: string;
  icCommand: string;
  // Các trường bổ sung từ endpoint /scenario-files/tree (tuỳ chọn để tương
  // thích với nơi vẫn dùng danh sách phẳng cũ, ví dụ AtwiWorkloadPage).
  folder?: string;
  title?: string;
  hasTitle?: boolean;
  tags?: string[];
  description?: string;
  aircraftCount?: number;
  startTime?: string | null;
  endTime?: string | null;
}

export interface ScenarioFolder {
  path: string;      // "" = thư mục gốc
  name: string;
  count: number;
  scenarios: ScenarioFile[];
}

export interface ScenarioTree {
  folders: ScenarioFolder[];
}

async function jsonOrThrow(res: Response, fallback: string) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { error?: string }).error || fallback);
  return data;
}

export const scenarioFileApi = {
  getScenarioFiles: async (): Promise<ScenarioFile[]> => {
    const res = await fetch(`${API_BASE}/scenario-files`);
    if (!res.ok) throw new Error('Failed to load scenario files');
    return res.json();
  },

  getScenarioTree: async (): Promise<ScenarioTree> => {
    const res = await fetch(`${API_BASE}/scenario-files/tree`);
    return jsonOrThrow(res, 'Failed to load scenario tree') as Promise<ScenarioTree>;
  },

  getScenarioFileContent: async (fileName: string): Promise<{fileName: string; baseName: string; icCommand: string; scnContent: string}> => {
    const res = await fetch(`${API_BASE}/scenario-files/${fileName}`);
    return jsonOrThrow(res, 'Failed to get file content') as Promise<{fileName: string; baseName: string; icCommand: string; scnContent: string}>;
  },

  updateScenarioFileContent: async (fileName: string, scnContent: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/scenario-files/${fileName}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scnContent }),
    });
    await jsonOrThrow(res, 'Failed to save file');
  },

  updateScenarioMetadata: async (
    fileName: string,
    meta: { title: string; tags: string[]; description: string },
  ): Promise<ScenarioFile> => {
    const res = await fetch(`${API_BASE}/scenario-files/metadata/${fileName}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(meta),
    });
    return jsonOrThrow(res, 'Failed to save metadata') as Promise<ScenarioFile>;
  },

  deleteScenarioFile: async (fileName: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/scenario-files/${fileName}`, { method: 'DELETE' });
    await jsonOrThrow(res, 'Failed to delete file');
  },

  uploadScenarioFile: async (file: File): Promise<{ overwritten: boolean; file: ScenarioFile }> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/scenario-files`, { method: 'POST', body: formData });
    return jsonOrThrow(res, 'Failed to upload file') as Promise<{ overwritten: boolean; file: ScenarioFile }>;
  },

  createFolder: async (name: string): Promise<{ path: string; name: string }> => {
    const res = await fetch(`${API_BASE}/scenario-files/folders`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    return jsonOrThrow(res, 'Failed to create folder') as Promise<{ path: string; name: string }>;
  },

  renameFolder: async (path: string, newName: string): Promise<{ path: string; name: string }> => {
    const res = await fetch(`${API_BASE}/scenario-files/folders/rename`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path, newName }),
    });
    return jsonOrThrow(res, 'Failed to rename folder') as Promise<{ path: string; name: string }>;
  },

  moveScenario: async (fileName: string, targetFolder: string): Promise<ScenarioFile> => {
    const res = await fetch(`${API_BASE}/scenario-files/move`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fileName, targetFolder }),
    });
    return jsonOrThrow(res, 'Failed to move scenario') as Promise<ScenarioFile>;
  },

  duplicateScenario: async (fileName: string): Promise<ScenarioFile> => {
    const res = await fetch(`${API_BASE}/scenario-files/duplicate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fileName }),
    });
    return jsonOrThrow(res, 'Failed to duplicate scenario') as Promise<ScenarioFile>;
  },
};
