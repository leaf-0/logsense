# LogSense - Real-time Network Log Analysis & Anomaly Detection

A full-stack application for real-time network log analysis and anomaly detection using machine learning.

## 🚀 Features

- **Real-time Log Analysis**: Process network logs in real-time or from uploaded files
- **Intelligent Anomaly Detection**: Automatic ML model selection for optimal anomaly detection
- **Interactive Dashboard**: Beautiful React-based UI with real-time charts and alerts
- **Multiple Log Formats**: Support for .csv, .log, and other common log formats
- **Real-time Alerts**: WebSocket-based live notifications for detected anomalies
- **Scalable Architecture**: Modular design for easy scaling and maintenance

## 🏗️ Architecture

```
network-analyzer/
├── backend/                 # FastAPI backend
│   ├── main.py             # Main application entry point
│   ├── api/                # API endpoints
│   ├── utils/              # Utility functions
│   ├── models/             # Database models
│   └── ml/                 # Machine learning modules
├── frontend/               # React frontend
│   └── src/
│       ├── pages/          # Page components
│       ├── components/     # Reusable components
│       └── App.jsx         # Main app component
├── logs/                   # Log files storage
└── data/                   # Database and processed data
```

## 🛠️ Tech Stack

### Backend
- **FastAPI**: Modern Python web framework
- **SQLAlchemy**: Database ORM
- **SQLite**: Lightweight database
- **Scikit-learn**: Machine learning library
- **Pandas**: Data processing
- **WebSockets**: Real-time communication

### Frontend
- **React**: UI framework
- **Tailwind CSS**: Styling
- **Chart.js**: Data visualization
- **Axios**: HTTP client
- **WebSocket**: Real-time updates

## 📋 Prerequisites

- Python 3.8+
- Node.js 16+
- npm or yarn

## 🚀 Quick Start

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
python main.py
```

### Frontend Setup
```bash
cd frontend
npm install
npm start
```

## 📊 Usage

1. **Upload Logs**: Drag and drop log files or configure real-time monitoring
2. **View Dashboard**: Monitor anomalies and system health in real-time
3. **Analyze Logs**: Browse processed logs with anomaly flags
4. **Get Alerts**: Receive real-time notifications for detected anomalies

## 🔧 Configuration

Configuration files and environment variables will be documented here.

## 🤝 Contributing

This is an open-source project. Contributions are welcome!

## 📄 License

MIT License - see LICENSE file for details.
