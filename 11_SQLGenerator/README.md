# 10 - Intelligent SQL Query Builder (Streamlit App)

A smart, interactive web application built with **Streamlit** that automatically generates complex T-SQL queries with optimized `LEFT JOIN` clauses based on user-selected columns from database views.

## 🪄 How It Works
1.  **Metadata Scanning**: The app automatically queries the database schema (`INFORMATION_SCHEMA.COLUMNS`) to fetch all available views, columns, and data types.
2.  **Graph Construction**: Using **NetworkX**, it maps out the database schema, automatically drawing edges (relationships) between different views that share common key columns (e.g., columns containing `ID` or `Key`).
3.  **Shortest Path JOINs**: When a user selects a set of columns across multiple views, the app calculates the shortest path in the schema graph using **Dijkstra's algorithm principles** to seamlessly generate the correct `LEFT JOIN` operations and table aliases.

## 📝 Key Features
*   **Intuitive UI**: Multiselect search bar with autocompletion for quick column discovery.
*   **Bilingual Support**: Fully switchable interface between English (EN) and Polish (PL).
*   **Smart Table Aliasing**: Generates clean, standard SQL table aliases based on upper-case letters (e.g., `vEmployeeDepartment` becomes `VED`).
*   **Performance Optimization**: Utilizes `@st.cache_data` to cache database metadata structure, preventing redundant server querying.
*   **Path Validation**: Displays warnings if chosen views do not share any relational path in the current graph structure.

## 🛠️ Prerequisites
This application requires a local database connection (SQL Server) and the following Python packages:

```bash
pip install streamlit networkx sqlalchemy pyodbc python-dotenv
```

## 🔑 Local Configuration
Make sure your master `.env` file contains your SQL Server instance details:
```text
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_SERVER=BARTEK\SQLEXPRESS
DB_NAME=BARTEK
```

## 🚀 How to Run
Unlike standard Python scripts, Streamlit applications must be launched via the Streamlit CLI. Navigate to the project directory and execute:

```bash
streamlit run app.py
```
