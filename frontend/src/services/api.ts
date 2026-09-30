import axios from 'axios';
import { Repository, FileInfo, AnalysisProgress } from '../types/repository';
import { CodeEntity, EntityDetail } from '../types/entity';
import { GraphData, GraphFilter } from '../types/graph';
import { QueryResponse } from '../types/query';

const apiClient = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  importRepository: async (source: string, type: 'local' | 'github'): Promise<Repository> => {
    const res = await apiClient.post('/repositories', { source, type });
    return res.data;
  },
  analyzeRepository: async (repoId: string): Promise<void> => {
    await apiClient.post(`/repositories/${repoId}/analyze`);
  },
  getRepository: async (repoId: string): Promise<Repository> => {
    const res = await apiClient.get(`/repositories/${repoId}`);
    return res.data;
  },
  getRepositories: async (): Promise<Repository[]> => {
    const res = await apiClient.get('/repositories');
    return res.data;
  },
  getFiles: async (repoId: string): Promise<FileInfo[]> => {
    const res = await apiClient.get(`/repositories/${repoId}/files`);
    return res.data;
  },
  getGraph: async (repoId: string, filters?: GraphFilter): Promise<GraphData> => {
    const res = await apiClient.get(`/repositories/${repoId}/graph`, { params: filters });
    return res.data;
  },
  getEntities: async (repoId: string, type?: string, search?: string): Promise<CodeEntity[]> => {
    const res = await apiClient.get(`/repositories/${repoId}/entities`, { params: { type, search } });
    return res.data;
  },
  getEntity: async (repoId: string, entityId: string): Promise<EntityDetail> => {
    const res = await apiClient.get(`/repositories/${repoId}/entities/${entityId}`);
    return res.data;
  },
  queryRepository: async (repoId: string, question: string): Promise<QueryResponse> => {
    const res = await apiClient.post(`/repositories/${repoId}/query`, { question });
    return res.data;
  },
  getStats: async (repoId: string): Promise<any> => {
    const res = await apiClient.get(`/repositories/${repoId}/stats`);
    return res.data;
  },
  getHealth: async (): Promise<any> => {
    const res = await apiClient.get('/health');
    return res.data;
  },
  getConfig: async (): Promise<any> => {
    const res = await apiClient.get('/config');
    return res.data;
  },
  getAnalysisStatus: async (repoId: string): Promise<AnalysisProgress> => {
    const res = await apiClient.get(`/repositories/${repoId}/analysis/status`);
    return res.data;
  }
};
