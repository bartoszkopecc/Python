import os
import pyodbc
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine,text
from sqlalchemy import URL
from sqlalchemy import NullPool
from collections import defaultdict
from graphviz import Digraph

script=Path(__file__).resolve().parent
env=script / '.env'
load_dotenv(dotenv_path=env,override=True) 

def main():
    rows=connect_SQL()   
    if rows:
        create_graph(rows)
    else:
        print("SQL did not provide results, check your query")

def connect_SQL():
    #=== GET SQL Credentials from .env ===#
    driver=os.getenv("DB_DRIVER")
    server=os.getenv("DB_SERVER")
    database=os.getenv("DB_NAME")

    if not all ([driver,server,database]):
        print("Error! Missing required login data from .env")
        return None

    connection_string=fr"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
    connection_url=URL.create('mssql+pyodbc',query={'odbc_connect':connection_string})

    try:
        engine=create_engine(connection_url,module=pyodbc,poolclass=NullPool)
        try:
            with engine.connect() as conn:
                results=conn.execute(text("""
                SELECT 
                    TABLE_NAME AS [TABLE_NAME],
                    COLUMN_NAME AS [COLUMN_NAME],
                    DATA_TYPE AS [DATA_TYPE]
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_NAME IN (
                    SELECT TABLE_NAME 
                    FROM INFORMATION_SCHEMA.VIEWS
                )
                ORDER BY TABLE_NAME, ORDINAL_POSITION"""))

                return results.fetchall()
        except Exception as e:
            print(f"Error during database query execution {e}")
            return None

    except Exception as e:
        print(f"Error during engine creation {e}")
        return None
    
def create_graph(rows):
    view_structure=defaultdict(list)
    column_structure=defaultdict(list)

    for row in rows:
        view=row.TABLE_NAME
        column=row.COLUMN_NAME
        type=row.DATA_TYPE

        view_structure[view].append((column,type))

        if "businessentityid" in column.lower():
            column_structure[column].append(view)

    dot=Digraph('ERD_Views',format='svg')
    dot.attr(rankdir='LR',size='20,20')
    dot.attr('node',shape='plaintext')

    for view,column in view_structure.items():
        html_label=(
            '<\n'
            '<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" BGCOLOR="#f4f4f4">\n'
            f'  <TR><TD BGCOLOR="#2c3e50"><B><FONT COLOR="white">{view}</FONT></B></TD></TR>\n'
        )
        for column,type in column:
            column_clean = column.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            type_clean = type.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
            if "businessentityid" in column_clean.lower():
                html_label+=f'<TR><TD ALIGN="LEFT" BGCCOLOR="#e8f4f8"><B>🔑 {column_clean}</B> <FONT COLOR="#7F8C8D">({type_clean})</FONT></TD></TR>'
            else:
                html_label+=f'<TR><TD ALIGN="LEFT"> {column_clean} <FONT COLOR="#7f8c8d">({type_clean})</FONT></TD></TR>'

        html_label+='</TABLE>>'
        dot.node(view,label=html_label)

    used_relations=set()

    for column,view_list in column_structure.items():
        if len(view_list)>1:
            for i in range(len(view_list)):
                for j in range(i+1, len(view_list)):
                    w1=view_list[i]
                    w2=view_list[j]

                    pair=tuple(sorted([w1,w2]))
                    if pair not in used_relations:
                        used_relations.add(pair)
                        dot.edge(w1,w2,label=column,fontsize="10",color="#3498db")


    os.environ["PATH"] += os.pathsep + r"C:\Program Files\Graphviz\bin"
    dot.render('diagram_view_erd',view=True)
    print("Diagram ready!")
                    
#=== Clear terminal window ===#
def clear_termina():
    os.system('cls' if os.name=='nt' else 'clear')

if __name__=="__main__":
    clear_termina()
    main()