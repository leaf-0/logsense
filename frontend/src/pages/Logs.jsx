import React, { useState, useEffect } from 'react';
import {
  FileText,
  Search,
  Filter,
  Download,
  RefreshCw,
  Eye,
  AlertTriangle,
  Shield,
  ChevronLeft,
  ChevronRight,
  Calendar,
  Clock,
  Globe,
  Activity
} from 'lucide-react';
import { useData } from '../context/DataContext';
import { useWebSocket } from '../context/WebSocketContext';
import { format } from 'date-fns';
import toast from 'react-hot-toast';

const Logs = () => {
  const { logs, api, loading } = useData();
  const { lastMessage } = useWebSocket();
  const [filteredLogs, setFilteredLogs] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState({
    anomaly_only: false,
    start_date: '',
    end_date: '',
    protocol: '',
    source_ip: '',
    destination_ip: ''
  });
  const [pagination, setPagination] = useState({
    page: 1,
    limit: 50,
    total: 0
  });
  const [selectedLog, setSelectedLog] = useState(null);
  const [showFilters, setShowFilters] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  // Load logs on component mount and when filters change
  useEffect(() => {
    loadLogs();
  }, [filters, pagination.page, pagination.limit]);

  // Auto-refresh when new logs arrive via WebSocket
  useEffect(() => {
    if (lastMessage && (lastMessage.type === 'log_update' || lastMessage.type === 'file_processed')) {
      loadLogs();
    }
  }, [lastMessage]);

  const loadLogs = async () => {
    try {
      const params = {
        skip: (pagination.page - 1) * pagination.limit,
        limit: pagination.limit,
        ...filters
      };

      const data = await api.logs.getAll(params);
      setFilteredLogs(data);

      // Update pagination total (this would come from API in real implementation)
      setPagination(prev => ({ ...prev, total: data.length }));
    } catch (error) {
      console.error('Failed to load logs:', error);
      toast.error('Failed to load logs');
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await loadLogs();
      toast.success('Logs refreshed');
    } catch (error) {
      toast.error('Failed to refresh logs');
    } finally {
      setRefreshing(false);
    }
  };

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }));
    setPagination(prev => ({ ...prev, page: 1 })); // Reset to first page
  };

  const handleSearch = (term) => {
    setSearchTerm(term);
    // In a real implementation, this would be sent to the API
    // For now, we'll filter locally
    if (!term) {
      setFilteredLogs(logs);
    } else {
      const filtered = logs.filter(log =>
        log.source_ip?.includes(term) ||
        log.destination_ip?.includes(term) ||
        log.protocol?.toLowerCase().includes(term.toLowerCase()) ||
        log.raw_log?.toLowerCase().includes(term.toLowerCase())
      );
      setFilteredLogs(filtered);
    }
  };

  const handlePageChange = (newPage) => {
    setPagination(prev => ({ ...prev, page: newPage }));
  };

  const handleExport = () => {
    // Create CSV content
    const headers = ['Timestamp', 'Source IP', 'Destination IP', 'Protocol', 'Anomaly', 'Score'];
    const csvContent = [
      headers.join(','),
      ...filteredLogs.map(log => [
        log.timestamp,
        log.source_ip || '',
        log.destination_ip || '',
        log.protocol || '',
        log.is_anomaly ? 'Yes' : 'No',
        log.anomaly_score || ''
      ].join(','))
    ].join('\n');

    // Download file
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `logs_${format(new Date(), 'yyyy-MM-dd_HH-mm')}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);

    toast.success('Logs exported successfully');
  };

  const getAnomalyBadge = (log) => {
    if (!log.is_anomaly) {
      return <span className="badge badge-success">Normal</span>;
    }

    const score = log.anomaly_score || 0;
    if (score < -0.5) {
      return <span className="badge badge-danger">High Risk</span>;
    } else if (score < -0.2) {
      return <span className="badge badge-warning">Medium Risk</span>;
    } else {
      return <span className="badge badge-info">Low Risk</span>;
    }
  };

  const getProtocolColor = (protocol) => {
    switch (protocol?.toUpperCase()) {
      case 'TCP': return 'text-blue-600';
      case 'UDP': return 'text-green-600';
      case 'ICMP': return 'text-orange-600';
      case 'HTTP': return 'text-purple-600';
      case 'HTTPS': return 'text-indigo-600';
      default: return 'text-gray-600';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Network Logs</h1>
          <p className="text-gray-600">View and analyze network log entries</p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={handleExport}
            className="btn btn-secondary flex items-center space-x-2"
          >
            <Download className="h-4 w-4" />
            <span>Export</span>
          </button>

          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="btn btn-secondary flex items-center space-x-2"
          >
            <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Search and Filters */}
      <div className="card">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between space-y-4 sm:space-y-0">
          {/* Search */}
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search logs..."
              value={searchTerm}
              onChange={(e) => handleSearch(e.target.value)}
              className="pl-10 input"
            />
          </div>

          {/* Filter Toggle */}
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`btn ${showFilters ? 'btn-primary' : 'btn-secondary'} flex items-center space-x-2`}
          >
            <Filter className="h-4 w-4" />
            <span>Filters</span>
          </button>
        </div>

        {/* Expanded Filters */}
        {showFilters && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Anomalies Only
                </label>
                <input
                  type="checkbox"
                  checked={filters.anomaly_only}
                  onChange={(e) => handleFilterChange('anomaly_only', e.target.checked)}
                  className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Protocol
                </label>
                <select
                  value={filters.protocol}
                  onChange={(e) => handleFilterChange('protocol', e.target.value)}
                  className="input"
                >
                  <option value="">All</option>
                  <option value="TCP">TCP</option>
                  <option value="UDP">UDP</option>
                  <option value="ICMP">ICMP</option>
                  <option value="HTTP">HTTP</option>
                  <option value="HTTPS">HTTPS</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Source IP
                </label>
                <input
                  type="text"
                  placeholder="e.g., 192.168.1.1"
                  value={filters.source_ip}
                  onChange={(e) => handleFilterChange('source_ip', e.target.value)}
                  className="input"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Destination IP
                </label>
                <input
                  type="text"
                  placeholder="e.g., 10.0.0.1"
                  value={filters.destination_ip}
                  onChange={(e) => handleFilterChange('destination_ip', e.target.value)}
                  className="input"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Start Date
                </label>
                <input
                  type="datetime-local"
                  value={filters.start_date}
                  onChange={(e) => handleFilterChange('start_date', e.target.value)}
                  className="input"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  End Date
                </label>
                <input
                  type="datetime-local"
                  value={filters.end_date}
                  onChange={(e) => handleFilterChange('end_date', e.target.value)}
                  className="input"
                />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Logs Table */}
      <div className="card p-0">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
          </div>
        ) : filteredLogs.length === 0 ? (
          <div className="text-center py-12">
            <FileText className="h-16 w-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No logs found</h3>
            <p className="text-gray-500">Try adjusting your filters or upload some log files</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Timestamp
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Source
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Destination
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Protocol
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Score
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {filteredLogs.map((log, index) => (
                    <tr
                      key={log.id || index}
                      className={`hover:bg-gray-50 ${log.is_anomaly ? 'bg-red-50' : ''}`}
                    >
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        <div className="flex items-center space-x-2">
                          <Clock className="h-4 w-4 text-gray-400" />
                          <div>
                            <div>{format(new Date(log.timestamp || Date.now()), 'MMM dd, yyyy')}</div>
                            <div className="text-xs text-gray-500">
                              {format(new Date(log.timestamp || Date.now()), 'HH:mm:ss')}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        <div className="flex items-center space-x-2">
                          <Globe className="h-4 w-4 text-gray-400" />
                          <div>
                            <div className="font-mono">{log.source_ip || 'N/A'}</div>
                            {log.source_port && (
                              <div className="text-xs text-gray-500">:{log.source_port}</div>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        <div className="flex items-center space-x-2">
                          <Globe className="h-4 w-4 text-gray-400" />
                          <div>
                            <div className="font-mono">{log.destination_ip || 'N/A'}</div>
                            {log.destination_port && (
                              <div className="text-xs text-gray-500">:{log.destination_port}</div>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm">
                        <span className={`font-medium ${getProtocolColor(log.protocol)}`}>
                          {log.protocol || 'Unknown'}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        {getAnomalyBadge(log)}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {log.anomaly_score ? (
                          <div className="flex items-center space-x-2">
                            <Activity className="h-4 w-4 text-gray-400" />
                            <span className="font-mono">{log.anomaly_score.toFixed(3)}</span>
                          </div>
                        ) : (
                          <span className="text-gray-400">-</span>
                        )}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        <button
                          onClick={() => setSelectedLog(log)}
                          className="text-primary-600 hover:text-primary-900 flex items-center space-x-1"
                        >
                          <Eye className="h-4 w-4" />
                          <span>View</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="bg-white px-4 py-3 flex items-center justify-between border-t border-gray-200 sm:px-6">
              <div className="flex-1 flex justify-between sm:hidden">
                <button
                  onClick={() => handlePageChange(pagination.page - 1)}
                  disabled={pagination.page === 1}
                  className="relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  onClick={() => handlePageChange(pagination.page + 1)}
                  disabled={pagination.page * pagination.limit >= pagination.total}
                  className="ml-3 relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                >
                  Next
                </button>
              </div>
              <div className="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm text-gray-700">
                    Showing{' '}
                    <span className="font-medium">
                      {(pagination.page - 1) * pagination.limit + 1}
                    </span>{' '}
                    to{' '}
                    <span className="font-medium">
                      {Math.min(pagination.page * pagination.limit, pagination.total)}
                    </span>{' '}
                    of{' '}
                    <span className="font-medium">{pagination.total}</span> results
                  </p>
                </div>
                <div>
                  <nav className="relative z-0 inline-flex rounded-md shadow-sm -space-x-px">
                    <button
                      onClick={() => handlePageChange(pagination.page - 1)}
                      disabled={pagination.page === 1}
                      className="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50"
                    >
                      <ChevronLeft className="h-5 w-5" />
                    </button>

                    {/* Page numbers */}
                    {Array.from({ length: Math.min(5, Math.ceil(pagination.total / pagination.limit)) }, (_, i) => {
                      const pageNum = i + 1;
                      return (
                        <button
                          key={pageNum}
                          onClick={() => handlePageChange(pageNum)}
                          className={`relative inline-flex items-center px-4 py-2 border text-sm font-medium ${
                            pageNum === pagination.page
                              ? 'z-10 bg-primary-50 border-primary-500 text-primary-600'
                              : 'bg-white border-gray-300 text-gray-500 hover:bg-gray-50'
                          }`}
                        >
                          {pageNum}
                        </button>
                      );
                    })}

                    <button
                      onClick={() => handlePageChange(pagination.page + 1)}
                      disabled={pagination.page * pagination.limit >= pagination.total}
                      className="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50"
                    >
                      <ChevronRight className="h-5 w-5" />
                    </button>
                  </nav>
                </div>
              </div>
            </div>
          </>
        )}
      </div>

      {/* Log Detail Modal */}
      {selectedLog && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div className="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
            <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" onClick={() => setSelectedLog(null)} />

            <div className="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-4xl sm:w-full">
              <div className="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-medium text-gray-900">Log Entry Details</h3>
                  <button
                    onClick={() => setSelectedLog(null)}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <span className="sr-only">Close</span>
                    <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Basic Information */}
                  <div className="space-y-4">
                    <h4 className="text-md font-medium text-gray-900">Basic Information</h4>

                    <div className="bg-gray-50 p-4 rounded-lg space-y-3">
                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Timestamp:</span>
                        <span className="text-sm text-gray-900">
                          {format(new Date(selectedLog.timestamp || Date.now()), 'MMM dd, yyyy HH:mm:ss')}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Source IP:</span>
                        <span className="text-sm text-gray-900 font-mono">
                          {selectedLog.source_ip || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Source Port:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.source_port || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Destination IP:</span>
                        <span className="text-sm text-gray-900 font-mono">
                          {selectedLog.destination_ip || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Destination Port:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.destination_port || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Protocol:</span>
                        <span className={`text-sm font-medium ${getProtocolColor(selectedLog.protocol)}`}>
                          {selectedLog.protocol || 'Unknown'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Packet Size:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.packet_size ? `${selectedLog.packet_size} bytes` : 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Duration:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.duration ? `${selectedLog.duration.toFixed(3)}s` : 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Flags:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.flags || 'N/A'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Anomaly Analysis */}
                  <div className="space-y-4">
                    <h4 className="text-md font-medium text-gray-900">Anomaly Analysis</h4>

                    <div className="bg-gray-50 p-4 rounded-lg space-y-3">
                      <div className="flex justify-between items-center">
                        <span className="text-sm font-medium text-gray-600">Status:</span>
                        {getAnomalyBadge(selectedLog)}
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Anomaly Score:</span>
                        <span className="text-sm text-gray-900 font-mono">
                          {selectedLog.anomaly_score ? selectedLog.anomaly_score.toFixed(6) : 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Anomaly Type:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.anomaly_type || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Confidence:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.confidence ? `${(selectedLog.confidence * 100).toFixed(1)}%` : 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Model Version:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.model_version || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">File Source:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.file_source || 'N/A'}
                        </span>
                      </div>

                      <div className="flex justify-between">
                        <span className="text-sm font-medium text-gray-600">Processed At:</span>
                        <span className="text-sm text-gray-900">
                          {selectedLog.processed_at ?
                            format(new Date(selectedLog.processed_at), 'MMM dd, yyyy HH:mm:ss') :
                            'N/A'
                          }
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Raw Log Data */}
                {selectedLog.raw_log && (
                  <div className="mt-6">
                    <h4 className="text-md font-medium text-gray-900 mb-3">Raw Log Data</h4>
                    <div className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-x-auto">
                      <pre className="text-sm font-mono whitespace-pre-wrap">
                        {selectedLog.raw_log}
                      </pre>
                    </div>
                  </div>
                )}

                {/* Parsed Data */}
                {selectedLog.parsed_data && (
                  <div className="mt-6">
                    <h4 className="text-md font-medium text-gray-900 mb-3">Parsed Data</h4>
                    <div className="bg-gray-50 p-4 rounded-lg overflow-x-auto">
                      <pre className="text-sm text-gray-900">
                        {JSON.stringify(selectedLog.parsed_data, null, 2)}
                      </pre>
                    </div>
                  </div>
                )}
              </div>

              <div className="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
                <button
                  onClick={() => setSelectedLog(null)}
                  className="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-primary-600 text-base font-medium text-white hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:ml-3 sm:w-auto sm:text-sm"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Logs;
