import csv
import json
import logging
import os
from typing import Any, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("Exporter")

def clean_and_validate(item: Dict[str, Any], required_keys: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Cleans extracted dictionary data (strips whitespace, handles formatting)
    and validates that required keys exist.
    """
    cleaned = {}
    for k, v in item.items():
        if isinstance(v, str):
            cleaned[k] = v.strip()
        else:
            cleaned[k] = v
            
    if required_keys:
        for rk in required_keys:
            if rk not in cleaned or cleaned[rk] is None or cleaned[rk] == "":
                logger.warning(f"Validation warning: Missing required key or empty value for key '{rk}' in record: {cleaned}")
                
    return cleaned

def save_to_json(data: List[Dict[str, Any]], filepath: str) -> bool:
    """
    Saves a list of dictionaries to a JSON file.
    """
    if not data:
        logger.warning("No data to export to JSON.")
        return False
        
    try:
        # Create output directories if they don't exist
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        logger.info(f"Successfully exported {len(data)} items to JSON at: {filepath}")
        return True
    except Exception as e:
        logger.error(f"Failed to export to JSON at {filepath}: {e}")
        return False

def save_to_csv(data: List[Dict[str, Any]], filepath: str) -> bool:
    """
    Saves a list of dictionaries to a CSV file.
    Uses all keys present in all dictionaries as headers.
    """
    if not data:
        logger.warning("No data to export to CSV.")
        return False
        
    try:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        
        # Get all unique keys from all dicts to build dynamic headers
        fieldnames = set()
        for item in data:
            fieldnames.update(item.keys())
        fieldnames = sorted(list(fieldnames))
        
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in data:
                # Fill in missing columns with None/empty string
                full_row = {field: row.get(field, "") for field in fieldnames}
                writer.writerow(full_row)
                
        logger.info(f"Successfully exported {len(data)} items to CSV at: {filepath}")
        return True
    except Exception as e:
        logger.error(f"Failed to export to CSV at {filepath}: {e}")
        return False

if __name__ == "__main__":
    print("Testing Exporter Utilities...")
    sample_data = [
        {"title": "  Awesome Product A  ", "price": "$19.99", "in_stock": True},
        {"title": "Product B", "price": "$29.99", "rating": "4.5"},
    ]
    
    # Test cleaning
    cleaned_data = [clean_and_validate(item, required_keys=["title", "price"]) for item in sample_data]
    print(f"Cleaned Data: {cleaned_data}")
    
    # Test file paths
    json_path = "./output_test/products.json"
    csv_path = "./output_test/products.csv"
    
    save_to_json(cleaned_data, json_path)
    save_to_csv(cleaned_data, csv_path)
    
    # Cleanup tests
    if os.path.exists(json_path):
        os.remove(json_path)
    if os.path.exists(csv_path):
        os.remove(csv_path)
    if os.path.exists("./output_test"):
        os.rmdir("./output_test")
    print("Exporter tests run successfully.")
