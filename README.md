# Robot Data Separator

This repository contains scripts to separate robots data from larger JSON files to reduce import size.

## Files

- **`separate_robots.py`** - Full-featured script with command line arguments
- **`simple_robot_filter.py`** - Simple script for basic usage
- **`select_robots.py`** - Script to select specific robots (configurable)
- **`interactive_robot_selector.py`** - Interactive script to choose robots at runtime
- **`README.md`** - This instruction file

## 🚀 Quick Start Options

### Option 1: Simple Filter (All Robots)
```bash
python simple_robot_filter.py
```
- Just change the filename at the top and run
- Creates `robots_only.json` with ALL robots

### Option 2: Select Specific Robots (Configurable)
```bash
python select_robots.py
```
- Edit the script to choose which robots to include/exclude
- More control over selection

### Option 3: Interactive Selection (Recommended)
```bash
python interactive_robot_selector.py
```
- **Best option for choosing robots!**
- Shows you all available robots
- Lets you pick exactly which ones you want
- No need to edit code

## 🎯 How to Choose Specific Robots

### Method 1: Interactive Script (Easiest)
1. Run: `python interactive_robot_selector.py`
2. Enter your JSON filename
3. See all available robots with counts
4. Choose from the menu:
   - Pick individual robots
   - Select "ALL robots"
   - Use "Custom selection" for multiple robots
5. Choose your output filename
6. Get your filtered data!

### Method 2: Edit the Configurable Script
In `select_robots.py`, change these lines:

```python
# Include only specific robots
INCLUDE_ROBOTS = ["Term.", "Robot1", "Robot2"]  # Add robot names you want

# OR exclude specific robots
EXCLUDE_ROBOTS = ["UnwantedRobot"]  # Add robots to exclude

# Choose which method to use
USE_INCLUDE_LIST = True  # True for include, False for exclude
```

### Method 3: Command Line (Advanced)
```bash
# Include only specific robots
python separate_robots.py your_file.json --include "Term.,Robot1"

# Exclude specific robots
python separate_robots.py your_file.json --exclude "UnwantedRobot"
```

## 📋 What Each Script Does

| Script | Purpose | Best For |
|--------|---------|----------|
| `simple_robot_filter.py` | Get ALL robots | Quick filtering |
| `select_robots.py` | Pre-configured selection | Repeatable filtering |
| `interactive_robot_selector.py` | Choose at runtime | **Selecting specific robots** |
| `separate_robots.py` | Command line control | Automation/scripts |

## 🔍 Example: Selecting Only "Term." Robot

### Using Interactive Script:
1. Run: `python interactive_robot_selector.py`
2. Enter your filename
3. Choose option 1 (if "Term." is first in the list)
4. Or use "Custom selection" and enter the number

### Using Configurable Script:
```python
# In select_robots.py
INCLUDE_ROBOTS = ["Term."]  # Only include Term. robot
USE_INCLUDE_LIST = True
```

## 📊 Expected Output

The scripts will show you:
- Total records loaded
- Available robots and their counts
- Records found after filtering
- Final robot breakdown
- File size reduction percentage

## 🛠️ Requirements

- Python 3.6 or higher
- No additional packages required (uses only built-in libraries)

## 🚨 Troubleshooting

- **File not found**: Make sure you've updated the filename in the script
- **JSON errors**: Ensure your file contains valid JSON
- **No robots found**: Check that your "Robô" field contains data
- **Interactive script not working**: Make sure you're running it in a terminal that supports input

## 💡 Tips

1. **Start with the interactive script** - it's the easiest way to see what robots you have
2. **Use the configurable script** if you need to run the same filter repeatedly
3. **Check the file size reduction** to see how much data you're saving
4. **Backup your original file** before running any scripts