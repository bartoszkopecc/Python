# 06 - SQL Data Warehouse Dependency Matrix

A data engineering script designed to parse local SQL files, strip comments, and map dependencies between database objects (tables, views, etc.) into an Excel matrix.

## 📝 Code Overview
*   **Code Cleaning**: Uses regular expressions (`re.sub`) to strip both single-line (`--`) and multi-line (`/* */`) comments from SQL files.
*   **Table Extraction**: Applies regex formatting (`(?:FROM|JOIN)\s+...`) to identify source tables and clean out brackets or technical keywords.
*   **Dependency Mapping**: Dynamically constructs a binary matrix (0 or 1) representing whether a specific database object references a given table.
*   **Reporting**: Aggregates total occurrences, sorts tables by frequency, and exports the final matrix directly into an Excel sheet (`_MACIERZ_ZALEZNOSCI_HURTOWNI.xlsx`) using Pandas.

## 🛠️ Prerequisites
This script requires **Pandas** and **OpenPyXL** (for Excel exports). Install them using pip:
```bash
pip install pandas openpyxl
```

## 🚀 How to Use
Import the function and pass the target directory containing your `.sql` files:
```python
from clean_script import clean_and_extract_tables

clean_and_extract_tables("path/to/your/sql/files")
```
