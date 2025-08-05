import React, { createContext, useContext, useEffect, useState, useRef } from 'react';
import toast from 'react-hot-toast';

const WebSocketContext = createContext();

export const useWebSocket = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocket must be used within a WebSocketProvider');
  }
  return context;
};

export const WebSocketProvider = ({ children }) => {
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [lastMessage, setLastMessage] = useState(null);
  const [messageHistory, setMessageHistory] = useState([]);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 5;

  const connect = () => {
    try {
      const wsUrl = process.env.NODE_ENV === 'production' 
        ? `wss://${window.location.host}/ws`
        : 'ws://localhost:8000/ws';
      
      const ws = new WebSocket(wsUrl);
      
      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        setConnectionStatus('connected');
        setSocket(ws);
        reconnectAttempts.current = 0;
        
        // Send initial connection message
        ws.send(JSON.stringify({
          type: 'connection',
          timestamp: new Date().toISOString(),
          message: 'Frontend connected'
        }));
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLastMessage(data);
          
          // Add to message history (keep last 100 messages)
          setMessageHistory(prev => {
            const newHistory = [...prev, { ...data, id: Date.now() }];
            return newHistory.slice(-100);
          });
          
          // Handle different message types
          handleMessage(data);
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
          // Handle plain text messages
          setLastMessage({ type: 'text', message: event.data, timestamp: new Date().toISOString() });
        }
      };

      ws.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason);
        setIsConnected(false);
        setConnectionStatus('disconnected');
        setSocket(null);
        
        // Attempt to reconnect if not a manual close
        if (event.code !== 1000 && reconnectAttempts.current < maxReconnectAttempts) {
          setConnectionStatus('reconnecting');
          const timeout = Math.pow(2, reconnectAttempts.current) * 1000; // Exponential backoff
          reconnectAttempts.current++;
          
          reconnectTimeoutRef.current = setTimeout(() => {
            console.log(`Reconnection attempt ${reconnectAttempts.current}/${maxReconnectAttempts}`);
            connect();
          }, timeout);
        } else if (reconnectAttempts.current >= maxReconnectAttempts) {
          setConnectionStatus('failed');
          toast.error('Failed to connect to real-time updates');
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setConnectionStatus('error');
      };

    } catch (error) {
      console.error('Error creating WebSocket connection:', error);
      setConnectionStatus('error');
    }
  };

  const disconnect = () => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    
    if (socket) {
      socket.close(1000, 'Manual disconnect');
    }
    
    setIsConnected(false);
    setConnectionStatus('disconnected');
    setSocket(null);
  };

  const sendMessage = (message) => {
    if (socket && isConnected) {
      const messageWithTimestamp = {
        ...message,
        timestamp: new Date().toISOString()
      };
      socket.send(JSON.stringify(messageWithTimestamp));
      return true;
    }
    return false;
  };

  const handleMessage = (data) => {
    switch (data.type) {
      case 'anomaly_alert':
        toast.error(`Anomaly Detected: ${data.message}`, {
          duration: 6000,
          icon: '🚨',
        });
        break;
        
      case 'log_update':
        if (data.anomalies > 0) {
          toast.warning(`${data.anomalies} anomalies detected in latest batch`, {
            duration: 4000,
            icon: '⚠️',
          });
        }
        break;
        
      case 'file_processed':
        toast.success(`File processed: ${data.filename} (${data.records_processed} records)`, {
          duration: 4000,
          icon: '📁',
        });
        break;
        
      case 'file_error':
        toast.error(`Error processing file: ${data.filename}`, {
          duration: 5000,
          icon: '❌',
        });
        break;
        
      case 'new_file_processed':
        toast.success(`New file detected and processed: ${data.filename}`, {
          duration: 4000,
          icon: '🔄',
        });
        break;
        
      default:
        // Handle other message types or log for debugging
        console.log('Received WebSocket message:', data);
    }
  };

  // Connect on mount
  useEffect(() => {
    connect();
    
    // Cleanup on unmount
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (socket) {
        socket.close(1000, 'Component unmount');
      }
    };
  }, []);

  // Heartbeat to keep connection alive
  useEffect(() => {
    if (isConnected && socket) {
      const heartbeat = setInterval(() => {
        sendMessage({ type: 'heartbeat' });
      }, 30000); // Send heartbeat every 30 seconds
      
      return () => clearInterval(heartbeat);
    }
  }, [isConnected, socket]);

  const value = {
    socket,
    isConnected,
    connectionStatus,
    lastMessage,
    messageHistory,
    connect,
    disconnect,
    sendMessage,
  };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};
