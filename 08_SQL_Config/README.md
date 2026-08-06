### 🔑 Database Configuration
Before running any database-related scripts (e.g., `05_SQLQuerys`), you must set up your local environment variables:
1. Copy the `.env.example` file and rename it to `.env`.
2. Open the `.env` file and fill in your local SQL Server connection details:
   ```text
   DB_DRIVER=Your ODBC Driver
   DB_SERVER=Your Server Name
   DB_NAME=Your Database Name
   ```
