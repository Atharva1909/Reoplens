import { useState, useEffect } from 'react';
import { Repository } from '../types/repository';
import { api } from '../services/api';

export const useRepository = (repoId?: string) => {
  const [repository, setRepository] = useState<Repository | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!repoId) return;
    const fetchRepo = async () => {
      setLoading(true);
      setError(null);
      try {
        const repo = await api.getRepository(repoId);
        setRepository(repo);
      } catch (err: any) {
        setError(err.message || 'Failed to load repository');
      } finally {
        setLoading(false);
      }
    };
    fetchRepo();
  }, [repoId]);

  return { repository, loading, error };
};
