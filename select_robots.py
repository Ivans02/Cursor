#!/usr/bin/env python3
"""
Script to select specific robots from JSON file and save them to a separate file.
You can choose which robots to include or exclude.
"""

import json
import sys
from pathlib import Path

# CHANGE THESE SETTINGS
INPUT_FILE = "your_file.json"  # Replace with your actual filename
OUTPUT_FILE = "selected_robots.json"

# OPTION 1: Include only specific robots (leave empty list to include all)
INCLUDE_ROBOTS = ["Term.", "Robot1", "Robot2"]  # Add robot names you want

# OPTION 2: Exclude specific robots (leave empty list to exclude none)
EXCLUDE_ROBOTS = []  # Add robot names you want to exclude

# OPTION 3: Use include list (True) or exclude list (False)
USE_INCLUDE_LIST = True  # Set to False to use exclude list instead

def filter_by_robot_selection(data):
    """Filter data based on robot selection criteria."""
    filtered_data = []
    
    for record in data:
        if "Robô" not in record or not record["Robô"]:
            continue
            
        robot_name = str(record["Robô"]).strip()
        
        if USE_INCLUDE_LIST:
            # Include only specified robots
            if INCLUDE_ROBOTS and robot_name in INCLUDE_ROBOTS:
                filtered_data.append(record)
            elif not INCLUDE_ROBOTS:  # If list is empty, include all
                filtered_data.append(record)
        else:
            # Exclude specified robots
            if robot_name not in EXCLUDE_ROBOTS:
                filtered_data.append(record)
    
    return filtered_data

def show_available_robots(data):
    """Show all available robots in the data."""
    robots = {}
    for record in data:
        if "Robô" in record and record["Robô"]:
            robot_name = str(record["Robô"]).strip()
            robots[robot_name] = robots.get(robot_name, 0) + 1
    
    print("\n📊 Available robots in your data:")
    print("-" * 40)
    for robot, count in sorted(robots.items()):
        print(f"  {robot}: {count} records")
    
    return robots

def main():
    """Main function to process the JSON file."""
    try:
        # Load the JSON file
        print(f"📁 Loading {INPUT_FILE}...")
        with open(INPUT_FILE, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        print(f"✅ Loaded {len(data)} total records")
        
        # Show available robots
        available_robots = show_available_robots(data)
        
        # Filter based on selection
        print(f"\n🔍 Filtering robots...")
        if USE_INCLUDE_LIST:
            if INCLUDE_ROBOTS:
                print(f"📋 Including only: {', '.join(INCLUDE_ROBOTS)}")
            else:
                print("📋 Including ALL robots (no filter)")
        else:
            if EXCLUDE_ROBOTS:
                print(f"❌ Excluding: {', '.join(EXCLUDE_ROBOTS)}")
            else:
                print("❌ No exclusions (including all)")
        
        filtered_data = filter_by_robot_selection(data)
        print(f"✅ Found {len(filtered_data)} matching records")
        
        # Save filtered data
        print(f"\n💾 Saving to {OUTPUT_FILE}...")
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as file:
            json.dump(filtered_data, file, indent=2, ensure_ascii=False)
        
        print(f"✅ Data saved successfully!")
        
        # Show final statistics
        final_robots = {}
        for record in filtered_data:
            robot_name = str(record["Robô"]).strip()
            final_robots[robot_name] = final_robots.get(robot_name, 0) + 1
        
        print(f"\n📈 Final robot breakdown:")
        print("-" * 30)
        for robot, count in sorted(final_robots.items()):
            print(f"  {robot}: {count} records")
        
        # Calculate size reduction
        original_size = Path(INPUT_FILE).stat().st_size
        filtered_size = Path(OUTPUT_FILE).stat().st_size
        reduction = ((original_size - filtered_size) / original_size) * 100
        
        print(f"\n📊 File size reduction:")
        print(f"  Original: {original_size:,} bytes")
        print(f"  Filtered: {filtered_size:,} bytes")
        print(f"  Reduction: {reduction:.1f}%")
        
    except FileNotFoundError:
        print(f"❌ Error: File '{INPUT_FILE}' not found.")
        print("   Please update INPUT_FILE with your actual filename.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()