import json
import os
import glob
import sys
from datetime import datetime
from typing import Dict, Any, Optional
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def load_json_file(file_path: str) -> Any:
    """Load JSON data from a file with error handling."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {file_path}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error reading {file_path}: {e}")
        return None

def get_file_data(directory: str) -> Dict[str, Any]:
    """Get all JSON data from files in a directory."""
    data = {}
    if not os.path.exists(directory):
        logger.warning(f"Directory not found: {directory}")
        return data
        
    json_files = glob.glob(os.path.join(directory, '*.json'))
    if not json_files:
        logger.warning(f"No JSON files found in {directory}")
        return data
        
    for file_path in json_files:
        file_name = os.path.basename(file_path)
        file_data = load_json_file(file_path)
        if file_data is not None:
            data[file_name] = file_data
            logger.info(f"Loaded {file_name}")
    return data

def create_snapshot() -> Dict[str, Any]:
    """Create a snapshot of all data files."""
    snapshot = {
        'timestamp': datetime.now().isoformat(),
        'clean_done': {},
        'list_data': {}
    }
    
    # Get base directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Load clean_done data
    clean_done_dir = os.path.join(base_dir, 'clean_done')
    if os.path.exists(clean_done_dir):
        snapshot['clean_done'] = get_file_data(clean_done_dir)
    
    # Load list_data
    list_data_dir = os.path.join(base_dir, 'list_data')
    if os.path.exists(list_data_dir):
        snapshot['list_data'] = get_file_data(list_data_dir)
    
    return snapshot

def save_snapshot() -> Optional[str]:
    """Save the snapshot to a file and return the file path."""
    try:
        snapshot = create_snapshot()
        if not snapshot.get('clean_done') and not snapshot.get('list_data'):
            logger.error("No data found to create snapshot")
            return None
            
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        snapshots_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots')
        output_file = os.path.join(snapshots_dir, f'snapshot_{timestamp}.json')
        
        # Create snapshots directory if it doesn't exist
        os.makedirs(snapshots_dir, exist_ok=True)
        
        # Save to file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Snapshot created successfully at: {output_file}")
        return output_file
        
    except Exception as e:
        logger.error(f"Failed to save snapshot: {e}", exc_info=True)
        return None

if __name__ == "__main__":
    logger.info("Starting data snapshot creation...")
    output_path = save_snapshot()
    if output_path:
        logger.info(f"Snapshot created at: {output_path}")
    else:
        logger.error("Failed to create snapshot")
