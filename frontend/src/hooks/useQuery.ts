import { useState } from 'react';
import { QueryResponse } from '../types/query';
import { api } from '../services/api';

export const useQuery = (repoId: string) => {
  const [question, setQuestion] = useState('');
  const [results, setResults] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const executeQuery = async (q: string) => {
    setQuestion(q);
    setLoading(true);
    setError(null);
    try {
      const res = await api.queryRepository(repoId, q);
      setResults(res);
    } catch (err: any) {
      setError(err.message || 'Query failed');
    } finally {
      setLoading(false);
    }
  };

  return { question, results, loading, error, executeQuery };
};
