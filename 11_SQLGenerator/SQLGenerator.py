import os
import pyodbc
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
import networkx as nx
import re
from collections import defaultdict
from sqlalchemy import create_engine, text

# Resolve script path and load environment variables
script = Path(__file__).resolve().parent
env = script / '.env'
load_dotenv(dotenv_path=env, override=True) 

# Set up the Streamlit page configuration
st.set_page_config(page_title="SQL Query Builder", page_icon="🪄", layout="wide")

# 1. DATABASE METADATA EXTRACTION FUNCTION (Fetches View columns and Procedure definitions)
@st.cache_data
def load_database_metadata():
    driver = os.getenv("DB_DRIVER")
    server = os.getenv("DB_SERVER")
    database = os.getenv("DB_NAME")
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
            G.add_node(proc_name)
            
            from_match = re.search(r"from\s+(?:\[?[a-zA-Z0-9_\]]+\)?\.)?\[?([a-zA-Z0-9_]+)\]?", code_lower)
            primary_view_from_code = from_match.group(1) if from_match else None
            
            for view_name in widoki_struktura.keys():
                if view_name.lower() in code_lower:
                    is_primary = (primary_view_from_code and view_name.lower() == primary_view_from_code.lower())
                    edge_key = "primary_source" if is_primary else "joined_source"
                    G.add_edge(proc_name, view_name, key=edge_key)
                    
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
        
        # --- NEW ACTION COMPONENT: SMART RESET BUTTON ---
        # Checks if there is any active selection to clear dynamically
        has_selections = False
        for key in st.session_state.keys():
            if (key.startswith("chk_") or key.startswith("proc_")) and st.session_state[key] == True:
                has_selections = True
                break
        
        if has_selections:
            # Displays a button to instantly flush the internal state memory parameters
            if st.button("🔄 Clear Selection / Reset", use_container_width=True):
                for key in list(st.session_state.keys()):
                    if key.startswith("chk_") or key.startswith("proc_"):
                        st.session_state[key] = False
                st.rerun() # Refresh the screen immediately to reflect changes
                
        st.markdown("💾 **" + os.getenv("DB_NAME", "Database") + "**")
        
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
                    # Restored to standard execution to avoid lockouts
                    if st.checkbox(f"⚙️ {proc_name}", key=f"proc_{proc_name}"):
                        wybrana_procedura = proc_name

        # TREE NODE 3: CORPORATE VIEW
        with st.expander("📂 Corporate View", expanded=False):
            st.write("*Folder is empty*")

    # --- RIGHT COLUMN: CENTRAL QUERY GENERATOR WORKSPACE OUTPUT ---
    with col_output:
        st.title(t["title"])
        st.markdown("---")

        # 4. SQL QUERY PIPELINE COMPUTATION BLOCKS
        # Case A: User selected a Stored Procedure to analyze instead of individual standalone views
        if wybrana_procedura and not wybrane_opcje_widokow:
            st.markdown(f"### ⚙️ {wybrana_procedura}")
            
            with st.expander("📄 Raw T-SQL Definition", expanded=False):
                st.code(procedury_struktura[wybrana_procedura], language="sql")
            
            st.markdown("---")
            st.markdown("#### Data Flow & Lineage Graph")
            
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
                        
            if not primary_view and joined_views:
                primary_view = joined_views.pop(0)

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
                <div style='background-color: #f8f9fa; border: 1px solid #dee2e6; 
                            border-left: 6px solid {border_color}; border-radius: 5px; 
                            padding: 12px; margin-bottom: 10px; box-shadow: 1px 1px 3px rgba(0,0,0,0.05);'>
                    <span style='font-size: 10px; color: {border_color}; font-weight: bold; text-transform: uppercase;'>{badge_text}</span><br>
                    <b style='color: #2c3e50; font-size: 14px;'>📊 {view_name}</b><br>
                    <span style='font-size: 12px; color: #7f8c8d;'>🔑 {keys_str}</span>
                </div>
                """

            st.markdown("<div style='text-align: center; font-weight: bold; margin-bottom: 5px;'>VIEWS FLOW</div>", unsafe_allow_html=True)
            
            if primary_view and not joined_views:
                v_col1, v_col2, v_col3 = st.columns(3)
                with v_col2:
                    st.markdown(render_view_card(primary_view, "#9b59b6", "Primary View (FROM)"), unsafe_allow_html=True)
                    
            elif primary_view and joined_views:
                vt_col1, vt_col2, vt_col3 = st.columns(3)
                with vt_col2:
                    st.markdown(render_view_card(primary_view, "#9b59b6", "Primary View (FROM)"), unsafe_allow_html=True)
                
                sorted_joined = sorted(joined_views)
                for i in range(0, len(sorted_joined), 3):
                    chunk = sorted_joined[i:i+3]
                    grid_cols = st.columns(3)
                    for idx, j_view in enumerate(chunk):
                        with grid_cols[idx]:
                            connects_to_primary = G.has_edge(j_view, primary_view)
                            if connects_to_primary:
                                card_html = render_view_card(j_view, "#9b59b6", "Connects to Primary")
                            else:
                                card_html = render_view_card(j_view, "#e67e22", "Connects to Secondary")
                            st.markdown(card_html, unsafe_allow_html=True)
            else:
                st.info("No input source views detected.")

            st.markdown("<div style='text-align: center; font-size: 20px; color: #bdc3c7;'>⬇️</div>", unsafe_allow_html=True)

            flow_col1, flow_col2, flow_col3 = st.columns(3)
            with flow_col2:
                st.markdown(
                    f"""
                    <div style='background-color: #e8f4f8; border: 2px solid #3498db; text-align: center;
                                border-radius: 5px; padding: 18px; box-shadow: 2px 2px 5px rgba(0,0,0,0.1); margin-top: 5px;'>
                        <span style='font-size: 10px; color: #2980b9; font-weight: bold; text-transform: uppercase;'>Stored Procedure</span><br>
                        <b style='color: #2c3e50; font-size: 15px;'>{wybrana_procedura}</b>
                    </div>
                    """, unsafe_allow_html=True)
                
                st.markdown("<div style='text-align: center; font-size: 20px; color: #bdc3c7;'>⬇️</div>", unsafe_allow_html=True)
                
                if target_tables:
                    for table in sorted(list(set(target_tables))):
                        st.markdown(
                            f"""
                            <div style='background-color: #f1f9f5; border: 1px solid #2ecc71; text-align: center;
                                        border-radius: 5px; padding: 18px; box-shadow: 1px 1px 3px rgba(0,0,0,0.05);'>
                                <span style='font-size: 10px; color: #27ae60; font-weight: bold; text-transform: uppercase;'>Target Table</span><br>
                                <b style='color: #2c3e50; font-size: 14px;'>🎯 {table}</b>
                            </div>
                            """, unsafe_allow_html=True)
                else:
                    st.markdown(
                        """
                        <div style='background-color: #fff9db; border: 1px solid #f59f00; text-align: center;
                                    border-radius: 5px; padding: 15px; font-style: italic; color: #f59f00; font-size: 13px;'>
                            No permanent output table detected.<br>(Pure SELECT or temp tables used)
                        </div>
                        """, unsafe_allow_html=True)

        # Case B: Standard operational views checkbox compilation query pipeline execution
        elif wybrane_opcje_widokow:
            mapowanie_wyboru = {}
            potrzebne_widoki = set()
            wybrane_kolumny_czyste = []
            
            for opcja in wybrane_opcje_widokow:
                kolumna_czysta, widok_czysty = opcja.split(" (")
                widok_czysty = widok_czysty.replace(")", "")
                
                mapowanie_wyboru[kolumna_czysta] = widok_czysty
                potrzebne_widoki.add(widok_czysty)
                wybrane_kolumny_czyste.append(kolumna_czysta)
                
            lista_widokow = list(potrzebne_widoki)
            tabela_glowna = lista_widokow[0]
            
            select_parts = []
            for k in wybrane_kolumny_czyste:
                w = mapowanie_wyboru[k]
                select_parts.append(f"    {get_alias(w)}.{k}")
                
            sql_select = "SELECT\n" + ",\n".join(select_parts)
            sql_from = f"\nFROM {tabela_glowna} AS {get_alias(tabela_glowna)}"
            sql_joins = ""
            
            for nastepny_widok in lista_widokow[1:]:
                try:
                    sciezka = nx.shortest_path(G, source=tabela_glowna, target=nastepny_widok)
                    for i in range(len(sciezka) - 1):
                        u = sciezka[i]
                        v = sciezka[i+1]
                        klucz_laczenia = G[u][v]['key']
                        
                        join_line = f"\nLEFT JOIN {v} AS {get_alias(v)} ON {get_alias(u)}.{klucz_laczenia} = {get_alias(v)}.{klucz_laczenia}"
                        if join_line not in sql_joins:
                            sql_joins += join_line
                except nx.NetworkXNoPath:
                    st.warning(t["no_path_warning"].format(nastepny_widok))

            pelny_sql = sql_select + sql_from + sql_joins

            st.markdown(t["result_header"])
            st.code(pelny_sql, language="sql")
            st.success(t["success_msg"])
        
        # Case C: Baseline default workspace environment state (No active parameters checked)
        else:
            st.info(t["info_msg"])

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
