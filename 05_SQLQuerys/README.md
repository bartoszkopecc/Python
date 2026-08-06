# 05 - SQL Queries & Python Integration

This project demonstrates how to connect a Python application to a relational database using **SQLAlchemy** and execute SQL queries to fetch data.

## 📝 Code Overview
* Uses `SQLAlchemy` to manage database connections and execute raw SQL statements safely.
* Dynamically resolves the project root directory using `pathlib` to import shared configuration files.
* Implements context managers (`with engine.connect()`) to ensure database connections are properly closed after execution.
* Fetches and iterates through database rows to display data in the console.

## 🛠️ Prerequisites
This script requires the SQLAlchemy library. Install it using pip:
```bash
pip install sqlalchemy
```
*Note: A configured and accessible database instance matching the connection string is required to run this script.*
