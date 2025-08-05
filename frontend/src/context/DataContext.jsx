import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';

const DataContext = createContext();

export const useData = () => {
  const context = useContext(DataContext);
  if (!context) {
    throw new Error('useData must be used within a DataProvider');
  }
  return context;
};

// Configure axios defaults
axios.defaults.baseURL = process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000';
axios.defaults.timeout = 30000;

// Add request interceptor for error handling
axios.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status >= 500) {
      toast.error('Server error occurred. Please try again.');
    } else if (error.response?.status === 404) {
      toast.error('Resource not found.');
    } else if (error.code === 'ECONNABORTED') {
      toast.error('Request timeout. Please try again.');
    }
    return Promise.reject(error);
  }
);

export const DataProvider = ({ children }) => {
  const [logs, setLogs] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [stats, setStats] = useState({
    total_logs: 0,
    anomalous_logs: 0,
    normal_logs: 0,
    anomaly_rate: 0,
    last_processed: null
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // API functions
  const api = {
    // Logs API
    logs: {
      getAll: async (params = {}) => {
        try {
          setLoading(true);
          const response = await axios.get('/api/logs/', { params });
          setLogs(response.data);
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        } finally {
          setLoading(false);
        }
      },

      getById: async (id) => {
        try {
          const response = await axios.get(`/api/logs/${id}`);
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      getStats: async () => {
        try {
          const response = await axios.get('/api/logs/stats/summary');
          setStats(response.data);
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      delete: async (id) => {
        try {
          await axios.delete(`/api/logs/${id}`);
          setLogs(prev => prev.filter(log => log.id !== id));
          toast.success('Log deleted successfully');
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      clearAll: async () => {
        try {
          await axios.delete('/api/logs/');
          setLogs([]);
          setStats(prev => ({ ...prev, total_logs: 0, anomalous_logs: 0, normal_logs: 0 }));
          toast.success('All logs cleared successfully');
        } catch (error) {
          setError(error.message);
          throw error;
        }
      }
    },

    // Analysis API
    analysis: {
      detectAnomalies: async (options = {}) => {
        try {
          const response = await axios.post('/api/analysis/detect', options);
          toast.success('Anomaly detection started');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      getModels: async () => {
        try {
          const response = await axios.get('/api/analysis/models');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      trainModel: async (modelName) => {
        try {
          const response = await axios.post(`/api/analysis/models/${modelName}/train`);
          toast.success(`Training started for ${modelName}`);
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      getMetrics: async () => {
        try {
          const response = await axios.get('/api/analysis/metrics');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      }
    },

    // Upload API
    upload: {
      uploadFile: async (file, options = {}) => {
        try {
          const formData = new FormData();
          formData.append('file', file);
          
          if (options.auto_analyze !== undefined) {
            formData.append('auto_analyze', options.auto_analyze);
          }

          const response = await axios.post('/api/upload/file', formData, {
            headers: {
              'Content-Type': 'multipart/form-data',
            },
            onUploadProgress: options.onProgress
          });
          
          toast.success(`File uploaded: ${file.name}`);
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      uploadMultiple: async (files, options = {}) => {
        try {
          const formData = new FormData();
          files.forEach(file => {
            formData.append('files', file);
          });
          
          if (options.auto_analyze !== undefined) {
            formData.append('auto_analyze', options.auto_analyze);
          }

          const response = await axios.post('/api/upload/files', formData, {
            headers: {
              'Content-Type': 'multipart/form-data',
            },
            onUploadProgress: options.onProgress
          });
          
          toast.success(`${files.length} files uploaded successfully`);
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      getStatus: async () => {
        try {
          const response = await axios.get('/api/upload/status');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      }
    },

    // Real-time API
    realtime: {
      startSimulation: async (filePath, speedMultiplier = 1.0) => {
        try {
          const response = await axios.post('/api/realtime/simulate/start', null, {
            params: { file_path: filePath, speed_multiplier: speedMultiplier }
          });
          toast.success('Real-time simulation started');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      stopSimulation: async () => {
        try {
          const response = await axios.post('/api/realtime/simulate/stop');
          toast.success('Simulation stopped');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      getSimulationStatus: async () => {
        try {
          const response = await axios.get('/api/realtime/simulate/status');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      startLiveGeneration: async (durationMinutes = 60, logsPerMinute = 100) => {
        try {
          const response = await axios.post('/api/realtime/generate/start', null, {
            params: { duration_minutes: durationMinutes, logs_per_minute: logsPerMinute }
          });
          toast.success('Live log generation started');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      },

      getAvailableFiles: async () => {
        try {
          const response = await axios.get('/api/realtime/files/available');
          return response.data;
        } catch (error) {
          setError(error.message);
          throw error;
        }
      }
    }
  };

  // Auto-refresh stats every 30 seconds
  useEffect(() => {
    const refreshStats = async () => {
      try {
        await api.logs.getStats();
      } catch (error) {
        // Silently fail for auto-refresh
        console.error('Failed to refresh stats:', error);
      }
    };

    // Initial load
    refreshStats();

    // Set up interval
    const interval = setInterval(refreshStats, 30000);
    return () => clearInterval(interval);
  }, []);

  const value = {
    logs,
    alerts,
    stats,
    loading,
    error,
    api,
    setLogs,
    setAlerts,
    setStats,
    setError
  };

  return (
    <DataContext.Provider value={value}>
      {children}
    </DataContext.Provider>
  );
};
