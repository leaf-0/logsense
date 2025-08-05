"""
Generate sample network log files for testing
"""

import os
import pandas as pd
import json
from datetime import datetime
import logging
from utils.log_processor import LogProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_csv_logs(filename: str, num_records: int = 1000):
    """Generate sample CSV log file"""
    try:
        processor = LogProcessor()
        df = processor.generate_sample_data(num_records)
        
        # Create logs directory if it doesn't exist
        os.makedirs("../logs/samples", exist_ok=True)
        
        filepath = f"../logs/samples/{filename}"
        df.to_csv(filepath, index=False)
        
        logger.info(f"Generated CSV log file: {filepath} ({num_records} records)")
        return filepath
        
    except Exception as e:
        logger.error(f"Error generating CSV logs: {e}")
        raise

def generate_json_logs(filename: str, num_records: int = 1000):
    """Generate sample JSON log file"""
    try:
        processor = LogProcessor()
        df = processor.generate_sample_data(num_records)
        
        # Convert DataFrame to JSON format
        logs_data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_records": num_records,
                "format": "network_logs",
                "version": "1.0"
            },
            "logs": df.to_dict('records')
        }
        
        # Create logs directory if it doesn't exist
        os.makedirs("../logs/samples", exist_ok=True)
        
        filepath = f"../logs/samples/{filename}"
        with open(filepath, 'w') as f:
            json.dump(logs_data, f, indent=2, default=str)
        
        logger.info(f"Generated JSON log file: {filepath} ({num_records} records)")
        return filepath
        
    except Exception as e:
        logger.error(f"Error generating JSON logs: {e}")
        raise

def generate_text_logs(filename: str, num_records: int = 1000):
    """Generate sample text log file in common log format"""
    try:
        processor = LogProcessor()
        df = processor.generate_sample_data(num_records)
        
        # Create logs directory if it doesn't exist
        os.makedirs("../logs/samples", exist_ok=True)
        
        filepath = f"../logs/samples/{filename}"
        
        with open(filepath, 'w') as f:
            # Write header comment
            f.write("# Network Log File\n")
            f.write(f"# Generated: {datetime.now().isoformat()}\n")
            f.write(f"# Records: {num_records}\n")
            f.write("# Format: timestamp src_ip:src_port -> dst_ip:dst_port protocol packet_size duration flags\n")
            f.write("#\n")
            
            # Write log entries
            for _, row in df.iterrows():
                timestamp = row['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                src = f"{row['source_ip']}:{row['source_port']}"
                dst = f"{row['destination_ip']}:{row['destination_port']}"
                protocol = row['protocol']
                size = int(row['packet_size'])
                duration = f"{row['duration']:.3f}"
                flags = row['flags'] if row['flags'] else '-'
                
                log_line = f"{timestamp} {src} -> {dst} {protocol} {size} {duration} {flags}\n"
                f.write(log_line)
        
        logger.info(f"Generated text log file: {filepath} ({num_records} records)")
        return filepath
        
    except Exception as e:
        logger.error(f"Error generating text logs: {e}")
        raise

def generate_all_sample_files():
    """Generate all types of sample log files"""
    try:
        files_generated = []
        
        # Generate different sizes of sample files
        sizes = [
            (100, "small"),
            (1000, "medium"),
            (5000, "large")
        ]
        
        for num_records, size_name in sizes:
            # CSV files
            csv_file = generate_csv_logs(f"network_logs_{size_name}.csv", num_records)
            files_generated.append(csv_file)
            
            # JSON files
            json_file = generate_json_logs(f"network_logs_{size_name}.json", num_records)
            files_generated.append(json_file)
            
            # Text files
            text_file = generate_text_logs(f"network_logs_{size_name}.log", num_records)
            files_generated.append(text_file)
        
        logger.info(f"Generated {len(files_generated)} sample log files")
        return files_generated
        
    except Exception as e:
        logger.error(f"Error generating sample files: {e}")
        raise

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "csv":
            filename = sys.argv[2] if len(sys.argv) > 2 else "sample_logs.csv"
            num_records = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
            generate_csv_logs(filename, num_records)
        elif sys.argv[1] == "json":
            filename = sys.argv[2] if len(sys.argv) > 2 else "sample_logs.json"
            num_records = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
            generate_json_logs(filename, num_records)
        elif sys.argv[1] == "text":
            filename = sys.argv[2] if len(sys.argv) > 2 else "sample_logs.log"
            num_records = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
            generate_text_logs(filename, num_records)
        elif sys.argv[1] == "all":
            generate_all_sample_files()
    else:
        # Default: generate all sample files
        generate_all_sample_files()
