"""
Log processing utilities for parsing and preprocessing network logs
"""

import pandas as pd
import numpy as np
import re
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import os

logger = logging.getLogger(__name__)

class LogProcessor:
    """
    Main log processing class for parsing and preprocessing network logs
    """
    
    def __init__(self):
        self.supported_formats = [".csv", ".log", ".txt", ".json"]
        self.common_patterns = {
            "ip": r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b',
            "timestamp": r'\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2}',
            "port": r':(\d+)',
            "protocol": r'\b(TCP|UDP|ICMP|HTTP|HTTPS|FTP|SSH)\b'
        }
    
    def process_file(self, file_path: str) -> pd.DataFrame:
        """
        Process a log file and return structured DataFrame
        """
        try:
            file_extension = os.path.splitext(file_path)[1].lower()
            
            if file_extension == ".csv":
                return self._process_csv(file_path)
            elif file_extension == ".json":
                return self._process_json(file_path)
            elif file_extension in [".log", ".txt"]:
                return self._process_text_log(file_path)
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
                
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
            raise
    
    def _process_csv(self, file_path: str) -> pd.DataFrame:
        """Process CSV log files"""
        try:
            # Try to read CSV with common delimiters
            for delimiter in [',', ';', '\t', '|']:
                try:
                    df = pd.read_csv(file_path, delimiter=delimiter)
                    if len(df.columns) > 1:  # Successfully parsed
                        break
                except:
                    continue
            
            # Standardize column names
            df = self._standardize_columns(df)
            
            # Parse and extract features
            df = self._extract_features(df)
            
            logger.info(f"Processed CSV file: {file_path} ({len(df)} records)")
            return df
            
        except Exception as e:
            logger.error(f"Error processing CSV file {file_path}: {e}")
            raise
    
    def _process_json(self, file_path: str) -> pd.DataFrame:
        """Process JSON log files"""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Handle different JSON structures
            if isinstance(data, list):
                df = pd.DataFrame(data)
            elif isinstance(data, dict):
                if 'logs' in data:
                    df = pd.DataFrame(data['logs'])
                else:
                    df = pd.DataFrame([data])
            else:
                raise ValueError("Unsupported JSON structure")
            
            # Standardize column names
            df = self._standardize_columns(df)
            
            # Parse and extract features
            df = self._extract_features(df)
            
            logger.info(f"Processed JSON file: {file_path} ({len(df)} records)")
            return df
            
        except Exception as e:
            logger.error(f"Error processing JSON file {file_path}: {e}")
            raise
    
    def _process_text_log(self, file_path: str) -> pd.DataFrame:
        """Process text-based log files"""
        try:
            with open(file_path, 'r') as f:
                lines = f.readlines()
            
            parsed_logs = []
            for line in lines:
                parsed_log = self._parse_log_line(line.strip())
                if parsed_log:
                    parsed_logs.append(parsed_log)
            
            df = pd.DataFrame(parsed_logs)
            
            # Standardize column names
            df = self._standardize_columns(df)
            
            # Parse and extract features
            df = self._extract_features(df)
            
            logger.info(f"Processed text log file: {file_path} ({len(df)} records)")
            return df
            
        except Exception as e:
            logger.error(f"Error processing text log file {file_path}: {e}")
            raise
    
    def _parse_log_line(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse a single log line using regex patterns"""
        if not line or line.startswith('#'):  # Skip empty lines and comments
            return None
        
        parsed = {"raw_log": line}
        
        # Extract timestamp
        timestamp_match = re.search(self.common_patterns["timestamp"], line)
        if timestamp_match:
            parsed["timestamp"] = timestamp_match.group()
        
        # Extract IP addresses
        ip_matches = re.findall(self.common_patterns["ip"], line)
        if len(ip_matches) >= 2:
            parsed["source_ip"] = ip_matches[0]
            parsed["destination_ip"] = ip_matches[1]
        elif len(ip_matches) == 1:
            parsed["source_ip"] = ip_matches[0]
        
        # Extract ports
        port_matches = re.findall(self.common_patterns["port"], line)
        if len(port_matches) >= 2:
            parsed["source_port"] = int(port_matches[0])
            parsed["destination_port"] = int(port_matches[1])
        elif len(port_matches) == 1:
            parsed["source_port"] = int(port_matches[0])
        
        # Extract protocol
        protocol_match = re.search(self.common_patterns["protocol"], line, re.IGNORECASE)
        if protocol_match:
            parsed["protocol"] = protocol_match.group().upper()
        
        return parsed
    
    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize column names to common format"""
        column_mapping = {
            # Common variations for source IP
            'src_ip': 'source_ip', 'srcip': 'source_ip', 'src': 'source_ip',
            'source': 'source_ip', 'src_addr': 'source_ip',
            
            # Common variations for destination IP
            'dst_ip': 'destination_ip', 'dstip': 'destination_ip', 'dst': 'destination_ip',
            'destination': 'destination_ip', 'dest_ip': 'destination_ip', 'dst_addr': 'destination_ip',
            
            # Common variations for ports
            'src_port': 'source_port', 'srcport': 'source_port',
            'dst_port': 'destination_port', 'dstport': 'destination_port',
            'dest_port': 'destination_port',
            
            # Common variations for protocol
            'proto': 'protocol', 'prot': 'protocol',
            
            # Common variations for packet size
            'size': 'packet_size', 'length': 'packet_size', 'bytes': 'packet_size',
            'packet_length': 'packet_size', 'pkt_size': 'packet_size',
            
            # Common variations for timestamp
            'time': 'timestamp', 'datetime': 'timestamp', 'ts': 'timestamp'
        }
        
        # Rename columns
        df = df.rename(columns=column_mapping)
        
        # Convert column names to lowercase for consistency
        df.columns = df.columns.str.lower()
        
        return df
    
    def _extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract additional features for ML processing"""
        try:
            # Convert timestamp to datetime if it exists
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
                
                # Extract time-based features
                df['hour'] = df['timestamp'].dt.hour
                df['day_of_week'] = df['timestamp'].dt.dayofweek
                df['is_weekend'] = df['day_of_week'].isin([5, 6])
            
            # Convert IP addresses to numerical features
            if 'source_ip' in df.columns:
                df['source_ip_numeric'] = df['source_ip'].apply(self._ip_to_int)
            
            if 'destination_ip' in df.columns:
                df['destination_ip_numeric'] = df['destination_ip'].apply(self._ip_to_int)
            
            # Convert ports to numeric
            for port_col in ['source_port', 'destination_port']:
                if port_col in df.columns:
                    df[port_col] = pd.to_numeric(df[port_col], errors='coerce')
            
            # Encode protocol
            if 'protocol' in df.columns:
                df['protocol_encoded'] = df['protocol'].astype('category').cat.codes
            
            # Fill missing values
            df = df.fillna(0)
            
            return df
            
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            return df
    
    def _ip_to_int(self, ip_str: str) -> int:
        """Convert IP address string to integer"""
        try:
            if pd.isna(ip_str) or not ip_str:
                return 0
            
            parts = ip_str.split('.')
            if len(parts) != 4:
                return 0
            
            return (int(parts[0]) << 24) + (int(parts[1]) << 16) + (int(parts[2]) << 8) + int(parts[3])
        except:
            return 0
    
    def get_feature_columns(self, df: pd.DataFrame) -> List[str]:
        """Get list of columns suitable for ML processing"""
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()

        # Exclude non-feature columns
        exclude_columns = ['id', 'raw_log', 'is_anomaly', 'anomaly_score', 'processed_at']
        feature_columns = [col for col in numeric_columns if col not in exclude_columns]

        return feature_columns

    def validate_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate processed data and return quality metrics"""
        validation_results = {
            "total_records": len(df),
            "valid_records": 0,
            "missing_data_percentage": 0,
            "data_quality_score": 0,
            "issues": []
        }

        try:
            # Check for missing critical fields
            critical_fields = ['source_ip', 'destination_ip']
            missing_critical = 0

            for field in critical_fields:
                if field in df.columns:
                    missing_count = df[field].isna().sum()
                    if missing_count > 0:
                        missing_critical += missing_count
                        validation_results["issues"].append(
                            f"Missing {field} in {missing_count} records"
                        )

            # Calculate overall missing data percentage
            total_cells = df.size
            missing_cells = df.isna().sum().sum()
            validation_results["missing_data_percentage"] = (missing_cells / total_cells) * 100

            # Calculate valid records (records with at least one IP address)
            valid_records = 0
            for field in critical_fields:
                if field in df.columns:
                    valid_records = max(valid_records, df[field].notna().sum())

            validation_results["valid_records"] = valid_records

            # Calculate data quality score
            if len(df) > 0:
                quality_score = (valid_records / len(df)) * 100
                validation_results["data_quality_score"] = quality_score

            # Add recommendations
            if validation_results["data_quality_score"] < 70:
                validation_results["issues"].append("Low data quality - consider data cleaning")

            if validation_results["missing_data_percentage"] > 30:
                validation_results["issues"].append("High percentage of missing data")

            return validation_results

        except Exception as e:
            logger.error(f"Error validating data: {e}")
            validation_results["issues"].append(f"Validation error: {str(e)}")
            return validation_results

    def generate_sample_data(self, num_records: int = 1000) -> pd.DataFrame:
        """Generate sample network log data for testing"""
        try:
            np.random.seed(42)  # For reproducible results

            # Generate timestamps
            base_time = datetime.now()
            timestamps = [
                base_time - pd.Timedelta(minutes=np.random.randint(0, 1440))
                for _ in range(num_records)
            ]

            # Generate IP addresses
            source_ips = [
                f"192.168.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}"
                for _ in range(num_records)
            ]

            destination_ips = [
                f"10.0.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}"
                for _ in range(num_records)
            ]

            # Generate ports
            common_ports = [80, 443, 22, 21, 25, 53, 110, 143, 993, 995]
            source_ports = np.random.randint(1024, 65535, num_records)
            destination_ports = [
                np.random.choice(common_ports) if np.random.random() < 0.7
                else np.random.randint(1, 65535)
                for _ in range(num_records)
            ]

            # Generate protocols
            protocols = np.random.choice(['TCP', 'UDP', 'ICMP'], num_records, p=[0.7, 0.25, 0.05])

            # Generate packet sizes
            packet_sizes = np.random.lognormal(mean=6, sigma=1, size=num_records).astype(int)
            packet_sizes = np.clip(packet_sizes, 64, 1500)  # Typical packet size range

            # Generate durations
            durations = np.random.exponential(scale=0.1, size=num_records)

            # Generate flags
            tcp_flags = ['SYN', 'ACK', 'FIN', 'RST', 'PSH', 'URG']
            flags = [
                ','.join(np.random.choice(tcp_flags, size=np.random.randint(1, 3), replace=False))
                if protocol == 'TCP' else ''
                for protocol in protocols
            ]

            # Create DataFrame
            df = pd.DataFrame({
                'timestamp': timestamps,
                'source_ip': source_ips,
                'destination_ip': destination_ips,
                'source_port': source_ports,
                'destination_port': destination_ports,
                'protocol': protocols,
                'packet_size': packet_sizes,
                'duration': durations,
                'flags': flags
            })

            # Add some anomalous records (5% of data)
            anomaly_count = int(num_records * 0.05)
            anomaly_indices = np.random.choice(num_records, anomaly_count, replace=False)

            # Create anomalies by modifying certain features
            for idx in anomaly_indices:
                anomaly_type = np.random.choice(['port_scan', 'large_packet', 'unusual_duration'])

                if anomaly_type == 'port_scan':
                    # Simulate port scanning - same source IP, multiple dest ports
                    df.loc[idx, 'destination_port'] = np.random.randint(1, 1024)
                    df.loc[idx, 'packet_size'] = np.random.randint(40, 100)
                    df.loc[idx, 'duration'] = np.random.uniform(0.001, 0.01)

                elif anomaly_type == 'large_packet':
                    # Unusually large packets
                    df.loc[idx, 'packet_size'] = np.random.randint(8000, 65535)
                    df.loc[idx, 'duration'] = np.random.uniform(1, 10)

                elif anomaly_type == 'unusual_duration':
                    # Unusually long connections
                    df.loc[idx, 'duration'] = np.random.uniform(300, 3600)

            # Process the generated data
            df = self._extract_features(df)

            logger.info(f"Generated {num_records} sample log records with {anomaly_count} anomalies")
            return df

        except Exception as e:
            logger.error(f"Error generating sample data: {e}")
            raise
