export interface Repository {
  id: string;
  name: string;
  source: string;
  type: 'local' | 'github';
  status: 'pending' | 'analyzing' | 'ready' | 'error';
  createdAt: string;
  updatedAt: string;
}

export interface FileInfo {
  id: string;
  path: string;
  name: string;
  size: number;
  language: string;
  type: 'file' | 'directory';
  children?: FileInfo[];
}

export interface AnalysisProgress {
  status: 'idle' | 'running' | 'completed' | 'error';
  stages: {
    name: string;
    status: 'pending' | 'running' | 'completed' | 'error';
    error?: string;
  }[];
}

export interface ScanResult {
  totalFiles: number;
  supportedFiles: number;
  classes: number;
  functions: number;
  imports: number;
  relationships: number;
}
