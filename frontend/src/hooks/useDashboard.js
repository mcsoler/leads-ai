import { useState, useEffect, useCallback } from 'react';
import { apiService } from '../services/apiService';

export const useDashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchStats = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const [dashboardResponse, aiStatsResponse] = await Promise.all([
        apiService.leads.getDashboardStats(),
        apiService.ai.getStats().catch(() => ({ data: { stats: null } }))
      ]);

      const dashboardData = dashboardResponse.data;
      const aiData = aiStatsResponse.data?.stats || null;

      setStats({
        ...dashboardData,
        aiStats: aiData
      });

    } catch (err) {
      console.error('Error fetching dashboard stats:', err);
      setError(apiService.handleError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  const refreshStats = useCallback(() => {
    fetchStats();
  }, [fetchStats]);

  return {
    stats,
    loading,
    error,
    refreshStats
  };
};