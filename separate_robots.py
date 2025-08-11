#!/usr/bin/env python3
"""
Script to separate robots data from a larger JSON file to reduce import size.
This script will filter the data to only include records with robot information.
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any

def load_json_file(file_path: str) -> List[Dict[str, Any]]:
    """Load JSON data from file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in file '{file_path}': {e}")
        sys.exit(1)

def filter_robots_data(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filter data to only include records with robot information."""
    robots_data = []
    
    for record in data:
        # Check if the record has a "Robô" field and it's not empty
        if "Robô" in record and record["Robô"] and str(record["Robô"]).strip():
            robots_data.append(record)
    
    return robots_data

def save_robots_data(data: List[Dict[str, Any]], output_file: str):
    """Save filtered robots data to a new JSON file."""
    try:
        with open(output_file, 'w', encoding='utf-8') as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        print(f"Robots data saved to '{output_file}'")
    except Exception as e:
        print(f"Error saving file: {e}")
        sys.exit(1)

def get_robot_statistics(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Get statistics about the robots data."""
    if not data:
        return {}
    
    robots = {}
    total_records = len(data)
    
    for record in data:
        robot_name = record.get("Robô", "Unknown")
        if robot_name not in robots:
            robots[robot_name] = 0
        robots[robot_name] += 1
    
    return {
        "total_records": total_records,
        "unique_robots": len(robots),
        "robot_counts": robots
    }

def main():
    """Main function to process the JSON file."""
    if len(sys.argv) < 2:
        print("Usage: python separate_robots.py <input_json_file> [output_file]")
        print("Example: python separate_robots.py trades.json robots_only.json")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "robots_only.json"
    
    print(f"Processing file: {input_file}")
    
    # Load the JSON data
    print("Loading JSON data...")
    data = load_json_file(input_file)
    print(f"Loaded {len(data)} total records")
    
    # Filter for robots data
    print("Filtering for robots data...")
    robots_data = filter_robots_data(data)
    print(f"Found {len(robots_data)} records with robot information")
    
    # Get statistics
    stats = get_robot_statistics(robots_data)
    if stats:
        print(f"\nRobots Statistics:")
        print(f"  Total robot records: {stats['total_records']}")
        print(f"  Unique robots: {stats['unique_robots']}")
        print(f"  Robot breakdown:")
        for robot, count in stats['robot_counts'].items():
            print(f"    {robot}: {count} records")
    
    # Save the filtered data
    print(f"\nSaving robots data to: {output_file}")
    save_robots_data(robots_data, output_file)
    
    # Calculate size reduction
    original_size = Path(input_file).stat().st_size
    filtered_size = Path(output_file).stat().st_size
    reduction = ((original_size - filtered_size) / original_size) * 100
    
    print(f"\nFile size reduction:")
    print(f"  Original: {original_size:,} bytes")
    print(f"  Filtered: {filtered_size:,} bytes")
    print(f"  Reduction: {reduction:.1f}%")

if __name__ == "__main__":
    main()