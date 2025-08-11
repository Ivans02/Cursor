#!/usr/bin/env python3
"""
Simple script to filter robots data from JSON file.
Just change the filename below and run!
"""

import json

# CHANGE THIS TO YOUR JSON FILENAME
INPUT_FILE = "your_file.json"  # Replace with your actual filename
OUTPUT_FILE = "robots_only.json"

def filter_robots():
    """Filter and save only robots data."""
    try:
        # Load the JSON file
        print(f"Loading {INPUT_FILE}...")
        with open(INPUT_FILE, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        print(f"Loaded {len(data)} total records")
        
        # Filter for robots data
        robots_data = []
        for record in data:
            if "Robô" in record and record["Robô"] and str(record["Robô"]).strip():
                robots_data.append(record)
        
        print(f"Found {len(robots_data)} records with robot information")
        
        # Save filtered data
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as file:
            json.dump(robots_data, file, indent=2, ensure_ascii=False)
        
        print(f"Robots data saved to {OUTPUT_FILE}")
        
        # Show robot breakdown
        robot_counts = {}
        for record in robots_data:
            robot = record["Robô"]
            robot_counts[robot] = robot_counts.get(robot, 0) + 1
        
        print("\nRobot breakdown:")
        for robot, count in robot_counts.items():
            print(f"  {robot}: {count} records")
            
    except FileNotFoundError:
        print(f"Error: File '{INPUT_FILE}' not found. Please change INPUT_FILE to your actual filename.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    filter_robots()