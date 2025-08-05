import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart
} from 'recharts';
import { useData } from '../../context/DataContext';
import { useWebSocket } from '../../context/WebSocketContext';

const LogActivityChart = ({ dateRange, timeRange }) => {
  const { api } = useData();
  const { lastMessage } = useWebSocket();
  const [chartData, setChartData] = useState([]);
  const [loading, setLoading] = useState(true);

  // Generate sample data for demonstration
  const generateSampleData = () => {
    const data = [];
    const now = new Date();
    const intervals = timeRange === '1H' ? 12 : timeRange === '6H' ? 24 : 48; // 5min, 15min, 30min intervals
    const intervalMs = timeRange === '1H' ? 5 * 60 * 1000 : timeRange === '6H' ? 15 * 60 * 1000 : 30 * 60 * 1000;

    for (let i = intervals; i >= 0; i--) {
      const timestamp = new Date(now.getTime() - (i * intervalMs));
      const baseNormal = Math.floor(Math.random() * 100) + 50;
      const baseAnomalies = Math.floor(Math.random() * 10) + 2;
      
      // Add some variation based on time of day
      const hour = timestamp.getHours();
      const multiplier = hour >= 9 && hour <= 17 ? 1.5 : 0.8; // Higher activity during business hours
      
      data.push({
        timestamp: timestamp.toISOString(),
        time: timestamp.toLocaleTimeString('en-US', { 
          hour: '2-digit', 
          minute: '2-digit',
          hour12: false 
        }),
        normal_logs: Math.floor(baseNormal * multiplier),
        anomalous_logs: Math.floor(baseAnomalies * (Math.random() * 0.5 + 0.75)),
        total_logs: 0
      });
    }

    // Calculate totals
    data.forEach(item => {
      item.total_logs = item.normal_logs + item.anomalous_logs;
    });

    return data;
  };

  useEffect(() => {
    setLoading(true);
    // Simulate API call delay
    const timer = setTimeout(() => {
      const data = generateSampleData();
      setChartData(data);
      setLoading(false);
    }, 500);

    return () => clearTimeout(timer);
  }, [dateRange, timeRange]);

  // Update chart with real-time data
  useEffect(() => {
    if (lastMessage && lastMessage.type === 'log_update') {
      setChartData(prevData => {
        const newData = [...prevData];
        const now = new Date();
        
        // Add new data point or update the latest one
        const latestPoint = newData[newData.length - 1];
        const latestTime = new Date(latestPoint.timestamp);
        
        if (now.getTime() - latestTime.getTime() > 5 * 60 * 1000) { // More than 5 minutes
          // Add new point
          newData.push({
            timestamp: now.toISOString(),
            time: now.toLocaleTimeString('en-US', { 
              hour: '2-digit', 
              minute: '2-digit',
              hour12: false 
            }),
            normal_logs: (lastMessage.count || 0) - (lastMessage.anomalies || 0),
            anomalous_logs: lastMessage.anomalies || 0,
            total_logs: lastMessage.count || 0
          });
          
          // Keep only the last N points
          const maxPoints = timeRange === '1H' ? 12 : timeRange === '6H' ? 24 : 48;
          return newData.slice(-maxPoints);
        } else {
          // Update latest point
          latestPoint.normal_logs += (lastMessage.count || 0) - (lastMessage.anomalies || 0);
          latestPoint.anomalous_logs += lastMessage.anomalies || 0;
          latestPoint.total_logs += lastMessage.count || 0;
          return newData;
        }
      });
    }
  }, [lastMessage, timeRange]);

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
          <p className="text-sm font-medium text-gray-900">{`Time: ${label}`}</p>
          {payload.map((entry, index) => (
            <p key={index} className="text-sm" style={{ color: entry.color }}>
              {`${entry.name}: ${entry.value.toLocaleString()}`}
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  if (loading) {
    return (
      <div className="h-64 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
          <defs>
            <linearGradient id="normalGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
              <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
            </linearGradient>
            <linearGradient id="anomalyGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3}/>
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
          <XAxis 
            dataKey="time" 
            stroke="#6b7280"
            fontSize={12}
            tickLine={false}
          />
          <YAxis 
            stroke="#6b7280"
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend />
          <Area
            type="monotone"
            dataKey="normal_logs"
            stackId="1"
            stroke="#3b82f6"
            fill="url(#normalGradient)"
            name="Normal Logs"
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="anomalous_logs"
            stackId="1"
            stroke="#ef4444"
            fill="url(#anomalyGradient)"
            name="Anomalous Logs"
            strokeWidth={2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default LogActivityChart;
