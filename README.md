# Robot Data Separator

This repository contains scripts to separate robots data from larger JSON files to reduce import size.

## Files

- **`separate_robots.py`** - Full-featured script with command line arguments
- **`simple_robot_filter.py`** - Simple script for basic usage
- **`README.md`** - This instruction file

## Quick Start (Recommended)

1. **Edit the simple script:**
   ```python
   # In simple_robot_filter.py, change this line:
   INPUT_FILE = "your_file.json"  # Replace with your actual filename
   ```

2. **Run the script:**
   ```bash
   python simple_robot_filter.py
   ```

3. **Check the output:**
   - The script will create `robots_only.json` with only the robots data
   - It will show you statistics about how many records were found

## Advanced Usage

Use the full-featured script for more control:

```bash
# Basic usage
python separate_robots.py your_file.json

# Specify output filename
python separate_robots.py your_file.json my_robots.json

# Get help
python separate_robots.py
```

## What It Does

The script will:
1. **Load** your JSON file
2. **Filter** to only include records where the "Robô" field has data
3. **Save** the filtered data to a new, smaller file
4. **Show statistics** about the robots found
5. **Calculate** the file size reduction

## Expected JSON Structure

Your JSON should have records like this:
```json
{
    "id": 1523,
    "Data": "2025-08-08",
    "Compra ou Venda": "Venda",
    "Entrada": 135970.0,
    "Saída": 136230.0,
    "Quantidade de Pontos": -260.0,
    "Valor": -52.0,
    "Robô": "Term.",
    "Dia da Semana": "Friday",
    "Contratos": 1
}
```

## Requirements

- Python 3.6 or higher
- No additional packages required (uses only built-in libraries)

## Troubleshooting

- **File not found**: Make sure you've updated the filename in the script
- **JSON errors**: Ensure your file contains valid JSON
- **No robots found**: Check that your "Robô" field contains data (not empty strings or null values)