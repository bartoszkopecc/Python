import os
import pyodbc
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
import networkx as nx
import re
from collections import defaultdict
from sqlalchemy import create_engine, text

script=Path(__file__).resolve().parent
env=script / '.env'
load_dotenv(dotenv_path=env,override=True) 

# Set up the Streamlit page configuration
st.set_page_config(page_title="SQL Query Builder", page_icon="🪄", layout="wide")

# 1. DATABASE METADATA EXTRACTION FUNCTION (Fetches View columns and Procedure definitions)
@st.cache_data
def load_database_metadata():
    #=== GET SQL Credentials from .env ===#
    driver=os.getenv("DB_DRIVER")
    server=os.getenv("DB_SERVER")
    database=os.getenv("DB_NAME")
    
    connection_url = f"mssql+pyodbc://@{server}/{database}?driver={driver}&trusted_connection=yes"
    
    try:
        engine = create_engine(connection_url)
        
        # Query A: Fetch all columns belonging to database Views
        views_query = """
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME IN (SELECT TABLE_NAME FROM INFORMATION_SCHEMA.VIEWS)
        """
        
        # Query B: Fetch names and raw definitions/source code of all Stored Procedures
        procs_query = """
        SELECT OBJECT_NAME(sm.object_id) AS ProcName, sm.definition AS ProcDefinition
        FROM sys.sql_modules sm
        JOIN sys.objects o ON sm.object_id = o.object_id
        WHERE o.type = 'P' AND o.is_ms_shipped = 0
        """
        
        with engine.connect() as connection:
            view_rows = connection.execute(text(views_query)).fetchall()
            proc_rows = connection.execute(text(procs_query)).fetchall()
            
        return {"views": view_rows, "procs": proc_rows}
    except Exception as e:
        return e

# Helper function to generate clean SQL table correlation aliases from capital letters
def get_alias(name):
    alias = "".join([char for char in name if char.isupper()])
    return alias if alias else name[:2].upper()

# 2. MAIN APPLICATION FUNCTION
def main():
    # Load combined database metadata from cache or server
    db_data = load_database_metadata()
    
    # Initialize interface language setup
    lang = st.sidebar.selectbox("🌐 Language / Język", ["PL", "EN"])
    t = get_translations(lang)

    # --- CRITICAL ERROR HANDLING BLOCK ---
    if isinstance(db_data, Exception) or not db_data:
        if isinstance(db_data, Exception):
            st.error(t["conn_error"].format(db_data))
        else:
            st.error(t["db_error"])
        st.stop()

    # Data structuring containers
    widoki_struktura = defaultdict(list)    # Format: { view_name: [(column, type), ...] }
    kolumny_do_widokow = defaultdict(list)  # Format: { column_name: [list_of_views] }
    procedury_struktura = {}                # Format: { proc_name: raw_definition_text }
    
    # Process View row metadata rows
    for row in db_data["views"]:
        widok = row.TABLE_NAME
        kolumna = row.COLUMN_NAME
        typ = row.DATA_TYPE
        widoki_struktura[widok].append((kolumna, typ))
        kolumny_do_widokow[kolumna].append(widok)

    # Process Stored Procedure metadata rows
    for row in db_data["procs"]:
        procedury_struktura[row.ProcName] = row.ProcDefinition

    # Initialize and build the NetworkX relationship mapping graph
    G = nx.Graph()
    for kolumna, lista_widokow in kolumny_do_widokow.items():
        if "id" in kolumna.lower() or "key" in kolumna.lower():
            if len(lista_widokow) > 1:
                for i in range(len(lista_widokow)):
                    for j in range(i + 1, len(lista_widokow)):
                        G.add_edge(lista_widokow[i], lista_widokow[j], key=kolumna)

    # Parse Procedure dependencies dynamically to inject Procedure paths into the NetworkX Graph
    for proc_name, proc_code in procedury_struktura.items():
        if proc_code:
            code_lower = proc_code.lower()
            
            # Register the procedure as a valid node in the graph
            G.add_node(proc_name)
            
            # Advanced Regex: Find the VERY FIRST view mentioned strictly after the FROM clause (Primary View)
            # It looks for FROM followed by optional spaces, brackets, schemas, and grabs the view name
            from_match = re.search(r"from\s+(?:\[?[a-zA-Z0-9_\]]+\)?\.)?\[?([a-zA-Z0-9_]+)\]?", code_lower)
            primary_view_from_code = from_match.group(1) if from_match else None
            
            # Scan for any known Views explicitly mentioned inside the procedure code
            for view_name in widoki_struktura.keys():
                if view_name.lower() in code_lower:
                    # Determine if this view is the designated primary driver (from the FROM clause)
                    is_primary = (primary_view_from_code and view_name.lower() == primary_view_from_code.lower())
                    edge_key = "primary_source" if is_primary else "joined_source"
                    
                    # Establish a dependency edge between the procedure and the view with the correct role tag
                    G.add_edge(proc_name, view_name, key=edge_key)
                    
                    # Parse target output table using regular expressions if INSERT INTO exists
                    insert_match = re.search(r"insert\s+into\s+([a-zA-Z0-9_\.]+)", code_lower)
                    if insert_match:
                        target_table = insert_match.group(1).split(".")[-1].replace("[", "").replace("]", "")
                        G.add_edge(proc_name, target_table, key="outputs_to")

    # 3. LAYOUT DEFINITION (1/3 for Object Explorer pane, 2/3 for central Query Workspace area)
    col_explorer, col_output = st.columns([1, 2], gap="large")

    # --- LEFT COLUMN: SSMS STYLE OBJECT EXPLORER TREE ---
    with col_explorer:
        st.markdown("### 🗄️ Object Explorer")
        search_term = st.text_input("🔍 Search box", placeholder=t["search_placeholder"]).lower()
        st.markdown("💾 **"+ os.getenv("DB_NAME") +"**")
        
        wybrane_opcje_widokow = []
        wybrana_procedura = None

        # TREE NODE 1: VIEWS EXPANDER WORKSPACE
        with st.expander("📂 Views", expanded=not bool(search_term == "")):
            for widok in sorted(widoki_struktura.keys()):
                kolumny = widoki_struktura[widok]
                view_matches = search_term in widok.lower()
                matching_columns = [k for k, _ in kolumny if search_term in k.lower()]
                column_matches = len(matching_columns) > 0
                
                if not search_term or view_matches or column_matches:
                    with st.expander(f"📊 {widok}", expanded=bool(search_term)):
                        for kolumna, typ in kolumny:
                            is_highlighted = search_term and search_term in kolumna.lower()
                            label_prefix = "🔑 " if ("id" in kolumna.lower() or "key" in kolumna.lower()) else "🔹 "
                            
                            label_text = f"{label_prefix}{kolumna} ({typ})"
                            if is_highlighted:
                                label_text = f"✨ **{kolumna}** ({typ})"
                                
                            if st.checkbox(label_text, key=f"chk_{widok}_{kolumna}"):
                                wybrane_opcje_widokow.append(f"{kolumna} ({widok})")

        # TREE NODE 2: PROCEDURES EXPANDER WORKSPACE
        proc_search_active = bool(search_term and any(search_term in p.lower() for p in procedury_struktura.keys()))
        with st.expander("📂 Procedures", expanded=proc_search_active):
            for proc_name in sorted(procedury_struktura.keys()):
                if not search_term or search_term in proc_name.lower():
                    if st.checkbox(f"⚙️ {proc_name}", key=f"proc_{proc_name}"):
                        wybrana_procedura = proc_name

        # TREE NODE 3: CORPORATE VIEW (Retained empty structural node placeholder context)
        with st.expander("📂 Corporate View", expanded=False):
            st.write("*Folder is empty*")

    # --- RIGHT COLUMN: CENTRAL QUERY GENERATOR WORKSPACE OUTPUT ---
    with col_output:
        st.title(t["title"])
        st.markdown("---")

        # 4. SQL QUERY PIPELINE COMPUTATION BLOCKS
        # Case A: User selected a Stored Procedure to analyze instead of individual standalone views
        if wybrana_procedura:
            st.markdown(f"### ⚙️ {wybrana_procedura}")
            
            # --- SECTION 1: RAW T-SQL DEFINITION (COLLAPSED BY DEFAULT) ---
            with st.expander("📄 Raw T-SQL Definition", expanded=False):
                st.code(procedury_struktura[wybrana_procedura], language="sql")
            
            st.markdown("---")
            st.markdown("#### 🔄 Data Flow & Lineage Graph")
            
            # Extract data mapping tokens from the NetworkX Graph
            primary_view = None
            joined_views = []
            target_tables = []
            
            if G.has_node(wybrana_procedura):
                for obj in G.neighbors(wybrana_procedura):
                    edge_data = G.get_edge_data(wybrana_procedura, obj)
                    relation_type = edge_data.get('key', '') if edge_data else ''
                    
                    if "outputs_to" in relation_type:
                        target_tables.append(obj)
                    elif "primary_source" in relation_type:
                        primary_view = obj
                    elif "joined_source" in relation_type:
                        joined_views.append(obj)
                        
            # Fallback logic: If regex missed the FROM clause but views exist, assign the first one as primary
            if not primary_view and joined_views:
                primary_view = joined_views.pop(0)

            # Helper function to generate clean custom HTML card blocks with specific color borders
            def render_view_card(view_name, border_color, badge_text):
                shared_keys = []
                if G.has_node(view_name):
                    for neighbor in G.neighbors(view_name):
                        if neighbor != wybrana_procedura:
                            k_data = G.get_edge_data(view_name, neighbor)
                            if k_data and k_data.get('key'):
                                shared_keys.append(k_data.get('key'))
                
                keys_str = f"Keys: {', '.join(list(set(shared_keys)))}" if shared_keys else "No explicit join keys"
                
                return f"""
                <div style='background-color: #f8f9fa; border: 1px solid #dee2e6; 
                            border-left: 6px solid {border_color}; border-radius: 5px; 
                            padding: 12px; margin-bottom: 10px; box-shadow: 1px 1px 3px rgba(0,0,0,0.05);'>
                    <span style='font-size: 10px; color: {border_color}; font-weight: bold; text-transform: uppercase;'>{badge_text}</span><br>
                    <b style='color: #2c3e50; font-size: 14px;'>📊 {view_name}</b><br>
                    <span style='font-size: 12px; color: #7f8c8d;'>🔑 {keys_str}</span>
                </div>
                """

            # --- SECTION 2: THE ADAPTIVE GRAPHICAL VIEWS CONTAINER ---
            st.markdown("<div style='text-align: center; font-weight: bold; margin-bottom: 5px;'>🔹 VIEWS FLOW</div>", unsafe_allow_html=True)
            
            # CASE 1: ONLY ONE SINGLE VIEW EXISTS (Center it perfectly)
            if primary_view and not joined_views:
                v_col1, v_col2, v_col3 = st.columns(3)
                with v_col2: # Render strictly inside the middle column container
                    card_html = render_view_card(primary_view, "#9b59b6", "Primary View (FROM)")
                    st.markdown(card_html, unsafe_allow_html=True)
                    
            # CASE 2: MULTIPLE VIEWS EXIST (Primary on top-center, joined views nicely sized and colored below)
            elif primary_view and joined_views:
                # Top tier: Primary View centered
                vt_col1, vt_col2, vt_col3 = st.columns(3)
                with vt_col2:
                    card_html = render_view_card(primary_view, "#9b59b6", "Primary View (FROM)")
                    st.markdown(card_html, unsafe_allow_html=True)
                
                # Bottom tier: Fixed-size grid layout for joined views (using 3 columns to match the top view width)
                sorted_joined = sorted(joined_views)
                
                # Iterate through views and display them in groups of 3 rows maximum
                for i in range(0, len(sorted_joined), 3):
                    chunk = sorted_joined[i:i+3]
                    grid_cols = st.columns(3) # Always create exactly 3 columns to lock the card width
                    
                    for idx, j_view in enumerate(chunk):
                        with grid_cols[idx]: # Assign each view to its respective fixed-width column slot
                            # Logic for Side-Borders:
                            # Does this view share a direct key connection with our Primary Driver View?
                            connects_to_primary = False
                            if G.has_edge(j_view, primary_view):
                                connects_to_primary = True
                            
                            if connects_to_primary:
                                # MODIFICATION: Matches the exact same purple color as the Primary View
                                card_html = render_view_card(j_view, "#9b59b6", "Connects to Primary")
                            else:
                                # Indirect connection / connected to other views -> Orange border remains
                                card_html = render_view_card(j_view, "#e67e22", "Connects to Secondary")
                                
                            st.markdown(card_html, unsafe_allow_html=True)

            else:
                st.info("No input source views detected.")

            st.markdown("<div style='text-align: center; font-size: 20px; color: #bdc3c7;'>⬇️</div>", unsafe_allow_html=True)

            # --- SECTION 3: CORE PROCEDURE & TARGET DESTINATION BLOCKS ---
            # Render lower architecture nodes centered under the views layout grid
            flow_col1, flow_col2, flow_col3 = st.columns(3)
            
            with flow_col2:
                # Central Procedure Identity Node Block
                st.markdown(
                    f"""
                    <div style='background-color: #e8f4f8; border: 2px solid #3498db; text-align: center;
                                border-radius: 5px; padding: 18px; box-shadow: 2px 2px 5px rgba(0,0,0,0.1); margin-top: 5px;'>
                        <span style='font-size: 10px; color: #2980b9; font-weight: bold; text-transform: uppercase;'>⚙️ Stored Procedure</span><br>
                        <b style='color: #2c3e50; font-size: 15px;'>{wybrana_procedura}</b>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
                
                st.markdown("<div style='text-align: center; font-size: 20px; color: #bdc3c7;'>⬇️</div>", unsafe_allow_html=True)
                
                # Centralized Destination Output Table Node Block
                if target_tables:
                    for table in sorted(list(set(target_tables))):
                        st.markdown(
                            f"""
                            <div style='background-color: #f1f9f5; border: 1px solid #2ecc71; text-align: center;
                                        border-radius: 5px; padding: 18px; box-shadow: 1px 1px 3px rgba(0,0,0,0.05);'>
                                <span style='font-size: 10px; color: #27ae60; font-weight: bold; text-transform: uppercase;'>💾 Target Table</span><br>
                                <b style='color: #2c3e50; font-size: 14px;'>🎯 {table}</b>
                            </div>
                            """, 
                            unsafe_allow_html=True
                        )
                else:
                    st.markdown(
                        """
                        <div style='background-color: #fff9db; border: 1px solid #f59f00; text-align: center;
                                    border-radius: 5px; padding: 15px; font-style: italic; color: #f59f00; font-size: 13px;'>
                            ⚠️ No permanent output table detected.<br>(Pure SELECT or temp tables used)
                        </div>
                        """, 
                        unsafe_allow_html=True
                    )

# Dictionary helper containing interface strings for cleaner token grouping
def get_translations(lang_code):
    translations = {
        "PL": {
            "title": "🪄 Inteligentny Kreator Zapytań SQL",
            "search_placeholder": "Szukaj w bazie...",
            "no_path_warning": "⚠️ Nie znaleziono automatycznego powiązania dla obiektu: **{}**. Połączenie w zapytaniu może być niepełne.",
            "result_header": "### 📋 Wygenerowane zapytanie T-SQL:",
            "success_msg": "Możesz teraz skopiować kod za pomocą ikony w prawym górnym rogu bloku kodu.",
            "info_msg": "💡 Zaznacz kolumny w folderze 'Views' lub procedurę w folderze 'Procedures' po lewej stronie, aby wygenerować zapytanie.",
            "db_error": "Nie udało się załadować struktury bazy danych. Sprawdź parametry połączenia w kodzie.",
            "conn_error": "Błąd połączenia z bazą danych (SQLAlchemy): {}"
        },
        "EN": {
            "title": "🪄 Intelligent SQL Query Builder",
            "search_placeholder": "Search database...",
            "no_path_warning": "⚠️ No automatic relationship found for object: **{}**. The query connections might be incomplete.",
            "result_header": "### 📋 Generated T-SQL Query:",
            "success_msg": "You can now copy the code using the icon in the top right corner of the code block.",
            "info_msg": "💡 Select columns inside the 'Views' folder or a procedure inside 'Procedures' on the left to generate the query.",
            "db_error": "Failed to load database structure. Check your connection parameters in the code.",
            "conn_error": "Database connection error (SQLAlchemy): {}"
        }
    }
    return translations[lang_code]

# Standard Python structural entry point boilerplate validation
if __name__ == "__main__":
    main()
