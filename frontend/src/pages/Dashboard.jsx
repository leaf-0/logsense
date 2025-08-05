import React, { useState, useEffect } from 'react';
import { Activity, AlertTriangle, FileText, TrendingUp, Clock, Shield, Filter, Download, RefreshCw } from 'lucide-react';
import { useData } from '../context/DataContext';
import { useWebSocket } from '../context/WebSocketContext';
import LogActivityChart from '../components/charts/LogActivityChart';
import AnomalyDistributionChart from '../components/charts/AnomalyDistributionChart';
import DateRangePicker from '../components/DateRangePicker';

const Dashboard = () => {
  const { stats, api, loading } = useData();
  const { isConnected, connectionStatus, lastMessage } = useWebSocket();
  const [recentActivity, setRecentActivity] = useState([]);
  const [dateRange, setDateRange] = useState({
    start: new Date(Date.now() - 24 * 60 * 60 * 1000), // 24 hours ago
    end: new Date()
  });
  const [refreshing, setRefreshing] = useState(false);
  const [timeRange, setTimeRange] = useState('1H');

  useEffect(() => {
    // Load initial data
    api.logs.getStats();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await api.logs.getStats();
    } catch (error) {
      console.error('Failed to refresh data:', error);
    } finally {
      setRefreshing(false);
    }
  };

  const handleTimeRangeChange = (range) => {
    setTimeRange(range);
    const now = new Date();
    let start;

    switch (range) {
      case '1H':
        start = new Date(now.getTime() - 60 * 60 * 1000);
        break;
      case '6H':
        start = new Date(now.getTime() - 6 * 60 * 60 * 1000);
        break;
      case '24H':
        start = new Date(now.getTime() - 24 * 60 * 60 * 1000);
        break;
      default:
        start = new Date(now.getTime() - 60 * 60 * 1000);
    }

    setDateRange({ start, end: now });
  };

  useEffect(() => {
    // Update recent activity when new messages arrive
    if (lastMessage) {
      setRecentActivity(prev => [
        {
          id: Date.now(),
          type: lastMessage.type || 'update',
          message: lastMessage.message || 'System update',
          timestamp: new Date(lastMessage.timestamp || Date.now()),
          severity: lastMessage.severity || 'info'
        },
        ...prev.slice(0, 9) // Keep last 10 activities
      ]);
    }
  }, [lastMessage]);

  const statCards = [
    {
      title: 'Total Logs',
      value: stats.total_logs?.toLocaleString() || '0',
      icon: FileText,
      color: 'bg-blue-500',
      change: '+12%',
      changeType: 'increase'
    },
    {
      title: 'Anomalies Detected',
      value: stats.anomalous_logs?.toLocaleString() || '0',
      icon: AlertTriangle,
      color: 'bg-red-500',
      change: `${stats.anomaly_rate?.toFixed(1) || '0'}%`,
      changeType: 'neutral'
    },
    {
      title: 'Normal Traffic',
      value: stats.normal_logs?.toLocaleString() || '0',
      icon: Shield,
      color: 'bg-green-500',
      change: '+5%',
      changeType: 'increase'
    },
    {
      title: 'Processing Rate',
      value: '1.2K/min',
      icon: TrendingUp,
      color: 'bg-purple-500',
      change: '+8%',
      changeType: 'increase'
    }
  ];

  const getActivityIcon = (type) => {
    switch (type) {
      case 'anomaly_alert':
        return <AlertTriangle className="h-4 w-4 text-red-500" />;
      case 'log_update':
        return <Activity className="h-4 w-4 text-blue-500" />;
      case 'file_processed':
        return <FileText className="h-4 w-4 text-green-500" />;
      default:
        return <Clock className="h-4 w-4 text-gray-500" />;
    }
  };

  const getActivityColor = (severity) => {
    switch (severity) {
      case 'high':
      case 'critical':
        return 'border-l-red-500';
      case 'medium':
        return 'border-l-yellow-500';
      case 'low':
        return 'border-l-green-500';
      default:
        return 'border-l-blue-500';
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600">Real-time network log analysis overview</p>
        </div>
        <div className="flex items-center space-x-3">
          {/* Date Range Picker */}
          <DateRangePicker
            startDate={dateRange.start}
            endDate={dateRange.end}
            onChange={setDateRange}
          />

          {/* Refresh Button */}
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="btn btn-secondary flex items-center space-x-2"
          >
            <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          {/* Connection Status */}
          <div className={`flex items-center space-x-2 px-3 py-1 rounded-full text-sm ${
            isConnected ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
          }`}>
            <div className={`w-2 h-2 rounded-full ${
              isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'
            }`}></div>
            <span>{isConnected ? 'Live' : 'Disconnected'}</span>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statCards.map((stat, index) => {
          const Icon = stat.icon;
          return (
            <div key={index} className="card">
              <div className="flex items-center">
                <div className={`p-3 rounded-lg ${stat.color}`}>
                  <Icon className="h-6 w-6 text-white" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">{stat.title}</p>
                  <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                </div>
              </div>
              <div className="mt-4 flex items-center">
                <span className={`text-sm font-medium ${
                  stat.changeType === 'increase' ? 'text-green-600' : 
                  stat.changeType === 'decrease' ? 'text-red-600' : 'text-gray-600'
                }`}>
                  {stat.change}
                </span>
                <span className="text-sm text-gray-500 ml-2">from last hour</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts and Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Log Activity Chart */}
        <div className="lg:col-span-2 card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-gray-900">Log Activity Timeline</h3>
            <div className="flex space-x-2">
              {['1H', '6H', '24H'].map((range) => (
                <button
                  key={range}
                  onClick={() => handleTimeRangeChange(range)}
                  className={`px-3 py-1 text-sm rounded-md transition-colors ${
                    timeRange === range
                      ? 'bg-primary-100 text-primary-700'
                      : 'text-gray-500 hover:bg-gray-100'
                  }`}
                >
                  {range}
                </button>
              ))}
            </div>
          </div>
          <LogActivityChart dateRange={dateRange} timeRange={timeRange} />
        </div>

        {/* Recent Activity */}
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Activity</h3>
          <div className="space-y-3">
            {recentActivity.length > 0 ? (
              recentActivity.map((activity) => (
                <div
                  key={activity.id}
                  className={`flex items-start space-x-3 p-3 border-l-4 bg-gray-50 rounded-r ${getActivityColor(activity.severity)}`}
                >
                  {getActivityIcon(activity.type)}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-900 truncate">{activity.message}</p>
                    <p className="text-xs text-gray-500">
                      {activity.timestamp.toLocaleTimeString()}
                    </p>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-8">
                <Clock className="h-8 w-8 text-gray-400 mx-auto mb-2" />
                <p className="text-gray-500">No recent activity</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Additional Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Anomaly Distribution */}
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Anomaly Distribution</h3>
          <AnomalyDistributionChart />
        </div>

        {/* Top Anomaly Types */}
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Top Anomaly Types</h3>
          <div className="space-y-3">
            {[
              { type: 'Port Scanning', count: 45, percentage: 35 },
              { type: 'Large Packets', count: 32, percentage: 25 },
              { type: 'Unusual Duration', count: 28, percentage: 22 },
              { type: 'Suspicious IPs', count: 23, percentage: 18 }
            ].map((anomaly, index) => (
              <div key={index} className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className={`w-3 h-3 rounded-full ${
                    index === 0 ? 'bg-red-500' :
                    index === 1 ? 'bg-orange-500' :
                    index === 2 ? 'bg-yellow-500' : 'bg-blue-500'
                  }`}></div>
                  <span className="text-sm font-medium text-gray-900">{anomaly.type}</span>
                </div>
                <div className="flex items-center space-x-2">
                  <span className="text-sm text-gray-600">{anomaly.count}</span>
                  <div className="w-16 bg-gray-200 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${
                        index === 0 ? 'bg-red-500' :
                        index === 1 ? 'bg-orange-500' :
                        index === 2 ? 'bg-yellow-500' : 'bg-blue-500'
                      }`}
                      style={{ width: `${anomaly.percentage}%` }}
                    ></div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* System Status */}
      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">System Status</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="flex items-center justify-between p-4 bg-green-50 rounded-lg">
            <div>
              <p className="text-sm font-medium text-green-900">API Server</p>
              <p className="text-xs text-green-700">Operational</p>
            </div>
            <div className="w-3 h-3 bg-green-500 rounded-full"></div>
          </div>
          <div className="flex items-center justify-between p-4 bg-green-50 rounded-lg">
            <div>
              <p className="text-sm font-medium text-green-900">Database</p>
              <p className="text-xs text-green-700">Connected</p>
            </div>
            <div className="w-3 h-3 bg-green-500 rounded-full"></div>
          </div>
          <div className={`flex items-center justify-between p-4 rounded-lg ${
            isConnected ? 'bg-green-50' : 'bg-red-50'
          }`}>
            <div>
              <p className={`text-sm font-medium ${
                isConnected ? 'text-green-900' : 'text-red-900'
              }`}>WebSocket</p>
              <p className={`text-xs ${
                isConnected ? 'text-green-700' : 'text-red-700'
              }`}>{connectionStatus}</p>
            </div>
            <div className={`w-3 h-3 rounded-full ${
              isConnected ? 'bg-green-500' : 'bg-red-500'
            }`}></div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
