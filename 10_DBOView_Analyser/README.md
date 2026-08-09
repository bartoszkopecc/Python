# 09 - SQL View ERD Diagram Generator

An automated database engineering tool that queries SQL Server view metadata, maps columns, and generates a visual **Entity-Relationship Diagram (ERD)** focused on business entity relationships using **Graphviz**.

## 📝 Key Features
*   **Metadata Extraction**: Queries `INFORMATION_SCHEMA.COLUMNS` to extract view names, column names, and data types without touching sensitive business data.
*   **Relationship Mapping**: Automatically identifies implicit relationships between views by pairing tables sharing the same primary identifier (`businessentityid`).
*   **HTML-Like Component Rendering**: Uses Graphviz `Digraph` to render highly detailed, styled database tables directly in an interactive SVG format.
*   **Robust Configuration**: Utilizes `python-dotenv` for secure database credential management and handles system Graphviz environment pathing seamlessly.

## 🛠️ Prerequisites
This script requires **Graphviz** to be installed on your operating system (and available at `C:\Program Files\Graphviz\bin` or added to system PATH), alongside the following libraries:

```bash
pip install sqlalchemy pyodbc python-dotenv graphviz
```

## 🚀 How to Run
Ensure your `.env` configuration file in the project directory contains valid credentials, then run:
```bash
python sql_erd_generator.py
```
