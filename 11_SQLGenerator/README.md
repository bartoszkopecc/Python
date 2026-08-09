# 10 - Intelligent SQL Query Builder & Data Lineage Analyzer

An advanced database engineering web application built with **Streamlit** that functions both as an automated T-SQL query generator and a visual **Data Lineage Analyzer** for Stored Procedures and Views.

## 🪄 Core Architecture & Flow
1.  **Dual Metadata Scanning**: The app queries `INFORMATION_SCHEMA.COLUMNS` to extract view structures, while simultaneously scanning `sys.sql_modules` to fetch definitions of active Stored Procedures.
2.  **Graph-Driven Lineage (NetworkX)**: 
    *   **Views**: Implicit connections are automatically mapped between different views sharing common key/ID columns.
    *   **Procedures**: Regex tokenizers parse procedure source code to detect source views (`FROM` / `JOIN` clauses) and destination endpoints (`INSERT INTO`).
3.  **Visual Dependency Flow**: When a user selects a Stored Procedure, the app extracts its neighbors from the NetworkX graph and renders a beautiful, structured HTML flowchart showing data source constraints, transformations, and final database target tables.

## 📝 Key Features
*   **SSMS-Style Object Explorer**: Tree-view navigation panel on the left with instant real-time filtering for both views and procedures.
*   **Advanced Visual Badges**: Automatically generates custom UI cards using color-coded borders (e.g., Purple for primary driver source tables, Green for destination targets).
*   **Dijkstra's Pathfinding JOINs**: Automatically connects missing schema steps using shortest path routing when building independent query segments.
*   **Fault-Tolerant Fallbacks**: Built-in regex guards handle edge cases where explicit targets aren't defined (e.g., pure SELECT operations or temporary staging tables).
*   **Multi-Language UI**: Fully localized interface handling English (EN) and Polish (PL) toggle states.

## 🛠️ Prerequisites
This tool requires a Microsoft SQL Server environment with proper access to metadata tables, plus the following libraries:

```bash
pip install streamlit networkx sqlalchemy pyodbc python-dotenv
```

## 🚀 How to Run
Navigate to the root directory containing the project folder and launch the web server via Streamlit CLI:
```bash
streamlit run SQLGenerator.py
```
