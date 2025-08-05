"""
Real-time log simulation and streaming utilities
"""

import asyncio
import os
import pandas as pd
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import random
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from sqlalchemy.orm import Session

from models.database import SessionLocal
from models.log_models import LogEntry
from utils.log_processor import LogProcessor
from utils.websocket_manager import ConnectionManager

logger = logging.getLogger(__name__)

class LogFileHandler(FileSystemEventHandler):
    """
    File system event handler for monitoring new log files
    """
    
    def __init__(self, processor_callback):
        self.processor_callback = processor_callback
        self.processed_files = set()
    
    def on_created(self, event):
        """Handle new file creation"""
        if not event.is_directory:
            file_path = event.src_path
            file_extension = os.path.splitext(file_path)[1].lower()
            
            # Check if it's a log file
            if file_extension in ['.csv', '.log', '.txt', '.json']:
                logger.info(f"New log file detected: {file_path}")
                
                # Wait a moment for file to be fully written
                asyncio.create_task(self._process_file_delayed(file_path))
    
    async def _process_file_delayed(self, file_path: str, delay: float = 2.0):
        """Process file after a delay to ensure it's fully written"""
        await asyncio.sleep(delay)
        
        if file_path not in self.processed_files:
            self.processed_files.add(file_path)
            await self.processor_callback(file_path)

class RealTimeLogSimulator:
    """
    Simulates real-time log streaming from static files
    """
    
    def __init__(self):
        self.is_running = False
        self.processor = LogProcessor()
        self.manager = ConnectionManager()
        self.simulation_speed = 1.0  # 1.0 = real-time, 2.0 = 2x speed
        self.batch_size = 10
        
    async def simulate_from_file(self, file_path: str, speed_multiplier: float = 1.0):
        """
        Simulate real-time streaming from a static log file
        """
        try:
            logger.info(f"Starting real-time simulation from: {file_path}")
            
            # Process the file to get structured data
            df = self.processor.process_file(file_path)
            
            if df.empty:
                logger.warning(f"No data found in file: {file_path}")
                return
            
            # Sort by timestamp if available
            if 'timestamp' in df.columns:
                df = df.sort_values('timestamp')
                
                # Calculate time differences for realistic streaming
                df['time_diff'] = df['timestamp'].diff().dt.total_seconds()
                df['time_diff'] = df['time_diff'].fillna(1.0)  # Default 1 second
            else:
                # If no timestamp, use fixed interval
                df['time_diff'] = 1.0
            
            self.is_running = True
            processed_count = 0
            
            # Stream logs in batches
            for i in range(0, len(df), self.batch_size):
                if not self.is_running:
                    break
                
                batch_df = df.iloc[i:i + self.batch_size]
                
                # Process batch
                await self._process_batch(batch_df, file_path)
                processed_count += len(batch_df)
                
                # Calculate delay based on timestamp differences
                if i + self.batch_size < len(df):
                    avg_delay = batch_df['time_diff'].mean()
                    delay = max(0.1, avg_delay / speed_multiplier)  # Minimum 0.1 second delay
                    await asyncio.sleep(delay)
                
                # Send progress update
                await self.manager.send_log_update({
                    "timestamp": datetime.now().isoformat(),
                    "count": len(batch_df),
                    "total_processed": processed_count,
                    "source": "simulation",
                    "file": os.path.basename(file_path)
                })
            
            logger.info(f"Simulation completed: {processed_count} logs processed from {file_path}")
            
        except Exception as e:
            logger.error(f"Error in real-time simulation: {e}")
            raise
    
    async def _process_batch(self, batch_df: pd.DataFrame, source_file: str):
        """Process a batch of logs and save to database"""
        try:
            db = SessionLocal()
            
            for _, row in batch_df.iterrows():
                log_entry = LogEntry(
                    timestamp=row.get('timestamp', datetime.now()),
                    source_ip=row.get('source_ip'),
                    destination_ip=row.get('destination_ip'),
                    source_port=int(row.get('source_port', 0)) if pd.notna(row.get('source_port')) else None,
                    destination_port=int(row.get('destination_port', 0)) if pd.notna(row.get('destination_port')) else None,
                    protocol=row.get('protocol'),
                    packet_size=int(row.get('packet_size', 0)) if pd.notna(row.get('packet_size')) else None,
                    duration=float(row.get('duration', 0)) if pd.notna(row.get('duration')) else None,
                    flags=row.get('flags'),
                    raw_log=row.get('raw_log'),
                    file_source=f"simulation:{os.path.basename(source_file)}",
                    # Add processed features
                    source_ip_numeric=int(row.get('source_ip_numeric', 0)) if pd.notna(row.get('source_ip_numeric')) else None,
                    destination_ip_numeric=int(row.get('destination_ip_numeric', 0)) if pd.notna(row.get('destination_ip_numeric')) else None,
                    protocol_encoded=int(row.get('protocol_encoded', 0)) if pd.notna(row.get('protocol_encoded')) else None
                )
                
                db.add(log_entry)
            
            db.commit()
            db.close()
            
        except Exception as e:
            logger.error(f"Error processing batch: {e}")
            if 'db' in locals():
                db.close()
    
    def stop_simulation(self):
        """Stop the current simulation"""
        self.is_running = False
        logger.info("Real-time simulation stopped")
    
    async def generate_live_logs(self, duration_minutes: int = 60, logs_per_minute: int = 100):
        """
        Generate live log data for demonstration
        """
        try:
            logger.info(f"Starting live log generation: {logs_per_minute} logs/min for {duration_minutes} minutes")
            
            self.is_running = True
            total_logs = 0
            interval = 60.0 / logs_per_minute  # Seconds between logs
            
            end_time = datetime.now() + timedelta(minutes=duration_minutes)
            
            while self.is_running and datetime.now() < end_time:
                # Generate a batch of logs
                batch_size = min(self.batch_size, logs_per_minute // 6)  # 6 batches per minute
                df = self.processor.generate_sample_data(batch_size)
                
                # Update timestamps to current time
                current_time = datetime.now()
                df['timestamp'] = [
                    current_time - timedelta(seconds=random.uniform(0, 60))
                    for _ in range(len(df))
                ]
                
                # Process batch
                await self._process_batch(df, "live_generation")
                total_logs += len(df)
                
                # Send update
                await self.manager.send_log_update({
                    "timestamp": datetime.now().isoformat(),
                    "count": len(df),
                    "total_generated": total_logs,
                    "source": "live_generation"
                })
                
                # Wait for next batch
                await asyncio.sleep(interval * batch_size)
            
            logger.info(f"Live log generation completed: {total_logs} logs generated")
            
        except Exception as e:
            logger.error(f"Error in live log generation: {e}")
            raise

class FolderMonitor:
    """
    Monitor a folder for new log files and process them automatically
    """
    
    def __init__(self, watch_directory: str = "../logs/incoming"):
        self.watch_directory = watch_directory
        self.observer = Observer()
        self.processor = LogProcessor()
        self.manager = ConnectionManager()
        
        # Create watch directory if it doesn't exist
        os.makedirs(watch_directory, exist_ok=True)
    
    async def start_monitoring(self):
        """Start monitoring the folder for new files"""
        try:
            logger.info(f"Starting folder monitoring: {self.watch_directory}")
            
            # Set up file handler
            handler = LogFileHandler(self._process_new_file)
            self.observer.schedule(handler, self.watch_directory, recursive=False)
            
            # Start observer
            self.observer.start()
            logger.info("Folder monitoring started")
            
            # Keep monitoring until stopped
            while True:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Error in folder monitoring: {e}")
            self.stop_monitoring()
    
    def stop_monitoring(self):
        """Stop folder monitoring"""
        if self.observer.is_alive():
            self.observer.stop()
            self.observer.join()
        logger.info("Folder monitoring stopped")
    
    async def _process_new_file(self, file_path: str):
        """Process a newly detected file"""
        try:
            logger.info(f"Processing new file: {file_path}")
            
            # Process the file
            df = self.processor.process_file(file_path)
            
            if df.empty:
                logger.warning(f"No data found in file: {file_path}")
                return
            
            # Save to database
            db = SessionLocal()
            records_added = 0
            
            for _, row in df.iterrows():
                log_entry = LogEntry(
                    timestamp=row.get('timestamp', datetime.now()),
                    source_ip=row.get('source_ip'),
                    destination_ip=row.get('destination_ip'),
                    source_port=int(row.get('source_port', 0)) if pd.notna(row.get('source_port')) else None,
                    destination_port=int(row.get('destination_port', 0)) if pd.notna(row.get('destination_port')) else None,
                    protocol=row.get('protocol'),
                    packet_size=int(row.get('packet_size', 0)) if pd.notna(row.get('packet_size')) else None,
                    duration=float(row.get('duration', 0)) if pd.notna(row.get('duration')) else None,
                    flags=row.get('flags'),
                    raw_log=row.get('raw_log'),
                    file_source=f"monitor:{os.path.basename(file_path)}",
                    # Add processed features
                    source_ip_numeric=int(row.get('source_ip_numeric', 0)) if pd.notna(row.get('source_ip_numeric')) else None,
                    destination_ip_numeric=int(row.get('destination_ip_numeric', 0)) if pd.notna(row.get('destination_ip_numeric')) else None,
                    protocol_encoded=int(row.get('protocol_encoded', 0)) if pd.notna(row.get('protocol_encoded')) else None
                )
                
                db.add(log_entry)
                records_added += 1
            
            db.commit()
            db.close()
            
            # Send notification
            await self.manager.broadcast_json({
                "type": "new_file_processed",
                "filename": os.path.basename(file_path),
                "records": records_added,
                "timestamp": datetime.now().isoformat()
            })
            
            logger.info(f"New file processed: {file_path} - {records_added} records")
            
        except Exception as e:
            logger.error(f"Error processing new file {file_path}: {e}")
