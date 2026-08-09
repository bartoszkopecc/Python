import os
import pyodbc
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool

# Wczytanie zmiennych środowiskowych z pliku .env
load_dotenv()

def get_engine():
    # Pobranie bezpiecznych danych z systemu zamiast wpisywania ich na sztywno
    driver = os.getenv("DB_DRIVER") 
    server = os.getenv("DB_SERVER")
    database = os.getenv("DB_NAME")
    
    if not all([driver, server, database]):
        print("Błąd: Brak wymaganych zmiennych środowiskowych w pliku .env")
        return None

    connection_string = fr"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
    connection_url = URL.create('mssql+pyodbc', query={'odbc_connect': connection_string})
    
    try:
        engine = create_engine(connection_url, module=pyodbc, poolclass=NullPool)
        return engine
    except Exception as e:
        print(f"Błąd podczas tworzenia silnika bazy danych: {e}")
        return None

if __name__ == "__main__":
    eng = get_engine()
    if eng:
        try:
            with eng.connect() as conn:
                print("Sukces! Połączenie z bazą danych zostało ustanowione.")
        except Exception as e:
            print(f"Błąd logowania do bazy danych: {e}")
