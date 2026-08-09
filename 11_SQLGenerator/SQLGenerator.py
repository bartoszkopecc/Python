import os
import streamlit as st
import networkx as nx
from collections import defaultdict
from sqlalchemy import create_engine, text
from pathlib import Path
from dotenv import load_dotenv

# Set up the Streamlit page configuration (must be the first Streamlit command)
st.set_page_config(page_title="SQL Query Builder", page_icon="🪄", layout="wide")

# Dictionary containing all interface strings for translation
LANG_DICT = {
    "PL": {
        "title": "🪄 Inteligentny Kreator Zapytań SQL",
        "subtitle": "Wybierz kolumny z konkretnych widoków, a system sam wygeneruje kod z odpowiednimi JOINami.",
        "search_label": "🔎 Wyszukaj i zaznacz kolumny do raportu (Format: Kolumna (Widok)):",
        "placeholder": "Wpisz np. NrUmowy, NIP...",
        "no_path_warning": "⚠️ Nie znaleziono automatycznego powiązania dla widoku: **{}**. Połączenie w zapytaniu może być niepełne.",
        "result_header": "### 📋 Wygenerowane zapytanie T-SQL:",
        "success_msg": "Możesz teraz skopiować kod za pomocą ikony w prawym górnym rogu bloku kodu.",
        "info_msg": "💡 Wybierz co najmniej jedną kolumnę powyżej, aby wygenerować zapytanie.",
        "db_error": "Nie udało się załadować struktury bazy danych. Sprawdź parametry połączenia w kodzie.",
        "conn_error": "Błąd połączenia z bazą danych (SQLAlchemy): {}"
    },
    "EN": {
        "title": "🪄 Intelligent SQL Query Builder",
        "subtitle": "Select columns from specific views, and the system will automatically generate the query with proper JOINs.",
        "search_label": "🔎 Search and select columns for the report (Format: Column (View)):",
        "placeholder": "Type e.g. CustomerID, OrderDate...",
        "no_path_warning": "⚠️ No automatic relationship found for view: **{}**. The query connections might be incomplete.",
        "result_header": "### 📋 Generated T-SQL Query:",
        "success_msg": "You can now copy the code using the icon in the top right corner of the code block.",
        "info_msg": "💡 Select at least one column above to generate the query.",
        "db_error": "Failed to load database structure. Check your connection parameters in the code.",
        "conn_error": "Database connection error (SQLAlchemy): {}"
    }
}

script=Path(__file__).resolve().parent
env=script / '.env'
load_dotenv(dotenv_path=env,override=True) 

# 1. DATABASE METADATA EXTRACTION FUNCTION
@st.cache_data
def load_database_metadata():
    # Database connection parameters
    driver=os.getenv("DB_DRIVER")
    server=os.getenv("DB_SERVER")
    database=os.getenv("DB_NAME")
    
    # Connection URL for SQLAlchemy using Windows Authentication
    connection_url = f"mssql+pyodbc://@{server}/{database}?driver={driver}&trusted_connection=yes"
    
    try:
        # Initialize SQLAlchemy Engine
        engine = create_engine(connection_url)
        
        # System query to fetch all views and their columns
        query = """
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME IN (SELECT TABLE_NAME FROM INFORMATION_SCHEMA.VIEWS)
        """
        
        # Execute the query securely within a connection block
        with engine.connect() as connection:
            result = connection.execute(text(query))
            rows = result.fetchall()
        return rows
    except Exception as e:
        # Pass the raw exception message to the UI handling later
        return e

# Load database metadata
db_result = load_database_metadata()

# Check if the result is an exception or an empty list
if isinstance(db_result, Exception) or not db_result:
    # Sidebar Language Selector (fallback placement if DB load fails)
    lang = st.sidebar.selectbox("🌐 Language / Język", ["PL", "EN"])
    t = LANG_DICT[lang]
    if isinstance(db_result, Exception):
        st.error(t["conn_error"].format(db_result))
    else:
        st.error(t["db_error"])
else:
    # 2. SIDEBAR CONFIGURATION (Language selector when DB connection is successful)
    lang = st.sidebar.selectbox("🌐 Language / Język", ["PL", "EN"])
    t = LANG_DICT[lang]

    # Sictionaries and lists to group metadata
    kolumny_do_widokow = defaultdict(list)  # Format: { column_name: [list_of_views] }
    opcje_wyswietlania = []                  # Format: ["Column (View)", ...]
    
    # Process rows fetched from the database
    for row in db_result:
        widok = row.TABLE_NAME
        kolumna = row.COLUMN_NAME
        
        kolumny_do_widokow[kolumna].append(widok)
        # Create a unique display text string for the multiselect widget
        opcje_wyswietlania.append(f"{kolumna} ({widok})")

    # Build the NetworkX graph representing the database schema connections
    G = nx.Graph()
    for kolumna, lista_widokow in kolumny_do_widokow.items():
        # Connect views based on typical key/id column naming patterns
        if "id" in kolumna.lower() or "key" in kolumna.lower():
            if len(lista_widokow) > 1:
                # Create edges between all views sharing the same key column
                for i in range(len(lista_widokow)):
                    for j in range(i + 1, len(lista_widokow)):
                        G.add_edge(lista_widokow[i], lista_widokow[j], key=kolumna)

    # 3. USER INTERFACE GENERATION (STREAMLIT)
    st.title(t["title"])
    st.subheader(t["subtitle"])

    # Sort display options alphabetically for easier search navigation
    opcje_wyswietlania = sorted(opcje_wyswietlania)

    # Multi-select search box widget with localized labels
    wybrane_opcje = st.multiselect(
        t["search_label"],
        options=opcje_wyswietlania,
        placeholder=t["placeholder"]
    )

    # 4. SQL QUERY GENERATION LOGIC
    if wybrane_opcje:
        mapowanie_wyboru = {}  # Format: { column: selected_view }
        potrzebne_widoki = set()
        wybrane_kolumny_czyste = []
        
        # Parse selected strings (e.g., "BusinessEntityID (vEmployee)" back to column and view components)
        for opcja in wybrane_opcje:
            kolumna_czysta, widok_czysty = opcja.split(" (")
            widok_czysty = widok_czysty.replace(")", "")  # Remove trailing bracket
            
            mapowanie_wyboru[kolumna_czysta] = widok_czysty
            potrzebne_widoki.add(widok_czysty)
            wybrane_kolumny_czyste.append(kolumna_czysta)
            
        lista_widokow = list(potrzebne_widoki)
        tabela_glowna = lista_widokow[0]  # The first selected view is set as the base table (FROM)
        
        # Helper function to generate clean SQL table aliases from capital letters
        def get_alias(name):
            alias = "".join([char for char in name if char.isupper()])
            return alias if alias else name[:2].upper()

        # Construct the SELECT segment of the query
        select_parts = []
        for k in wybrane_kolumny_czyste:
            w = mapowanie_wyboru[k]
            select_parts.append(f"    {get_alias(w)}.{k}")
            
        sql_select = "SELECT\n" + ",\n".join(select_parts)
        sql_from = f"\nFROM {tabela_glowna} AS {get_alias(tabela_glowna)}"
        sql_joins = ""
        
        # Connect remaining views using the shortest path algorithm via NetworkX
        for nastepny_widok in lista_widokow[1:]:
            try:
                # Find the shortest path between the base table and target view in the graph
                sciezka = nx.shortest_path(G, source=tabela_glowna, target=nastepny_widok)
                
                # Traverse the path to build necessary SQL LEFT JOIN statements
                for i in range(len(sciezka) - 1):
                    u = sciezka[i]
                    v = sciezka[i+1]
                    klucz_laczenia = G[u][v]['key']
                    
                    join_line = f"\nLEFT JOIN {v} AS {get_alias(v)} ON {get_alias(u)}.{klucz_laczenia} = {get_alias(v)}.{klucz_laczenia}"
                    # Prevent adding duplicate JOIN clauses
                    if join_line not in sql_joins:
                        sql_joins += join_line
            except nx.NetworkXNoPath:
                # Show warning message if views have no connected path via key columns
                st.warning(t["no_path_warning"].format(nastepny_widok))

        # Assemble the final T-SQL code
        pelny_sql = sql_select + sql_from + sql_joins

        # DISPLAY RESULTS
        st.markdown(t["result_header"])
        st.code(pelny_sql, language="sql")
        st.success(t["success_msg"])
    else:
        # Info box displayed when no columns are chosen
        st.info(t["info_msg"])