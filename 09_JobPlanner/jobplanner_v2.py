import os
import datetime
import win32com.client
import streamlit as st
from jira import JIRA
from dotenv import load_dotenv
from pathlib import Path
import pythoncom

def main():
    st.set_page_config(page_title="Job Planner",page_icon="📋", layout="wide")
    st.title("Zaplanuj swój dzień 📅")

    ZadaniaJIRA,Kalendarz=st.columns(2)

    with ZadaniaJIRA:
        st.header("Zadania JIRA")
        issues=get_jira_issues()

        if isinstance(issues,list):
            for issue in issues:
                st.button(f"**{issue.key}**: {issue.fields.summary}")
        else:
            st.error(issues)        

    with Kalendarz:
        st.header("Kalendarz")
        meetings=get_outlook_meetings()

        if isinstance(meetings,list):
            if not meetings:
                st.info("Brak zaplanowanych spotkać")
            else:
                for meeting in meetings:
                    st.write(f"📋 ' {meeting['start']} - {meeting['end']} **{meeting['subject']}**")
        else:
            st.error(f"Nie udało się pobrać kalendarza. {meetings}")


def get_jira_issues():
    raw_env=os.path.expandvars(r"C:\Users\%USERNAME%\AppData\Local\Python\.env")
    load_dotenv(dotenv_path=raw_env)

    jira_server=os.getenv("JIRA_SERVER")
    jira_user=os.getenv("JIRA_USER")
    jira_token=os.getenv("JIRA_TOKEN")

    if not jira_server or not jira_token or not jira_user:
        return "Błąd połączenia z JIRA, brakuje parametru jednego z lub wszystkich API / Login / Server"
    try:
        jira=JIRA(options={'server':jira_server},basic_auth=(jira_user,jira_token))
        issues=jira.search_issues("project='HFP' ORDER BY key")
        return list(issues)

    except Exception as e:
        return e

def get_outlook_meetings():
    try:
        pythoncom.CoInitialize()

        outlook = win32com.client.Dispatch("Outlook.Application")
        namespace = outlook.GetNamespace("MAPI")
        calendar = namespace.GetDefaultFolder(9)  # 9 = Kalendarz
        appointments = calendar.Items

        # Bardzo ważne: Sortowanie i włączenie spotkań cyklicznych przed nałożeniem filtru
        appointments.Sort("[Start]")
        appointments.IncludeRecurrences = True

        # Pobieranie dzisiejszej daty
        today = datetime.date.today()
        
        # POPRAWKA FORMATU: Outlook Jet/MAPI w polskiej wersji językowej najlepiej 
        # toleruje filtrowanie tekstowe w formacie: ROK/MIESIĄC/DZIEŃ GODZINA
        start_filter = today.strftime("%Y/%m/%d 00:00")
        end_filter = today.strftime("%Y/%m/%d 23:59")
        
        # Budujemy zapytanie filtrujące
        restriction = f"[Start] >= '{start_filter}' AND [End] <= '{end_filter}'"
        
        # Filtrujemy dane po stronie Outlooka - dostaniemy TYLKO dzisiejsze spotkania
        filtered_appointments = appointments.Restrict(restriction)
        
        meetings_list = []

        for app in filtered_appointments:
            try:
                # Ponieważ dostajemy tylko odfiltrowane, dzisiejsze elementy,
                # wyciągamy ich czasy rozpoczęcia i zakończenia bezpośrednio
                app_start = app.Start.replace(tzinfo=None)
                app_end = app.End.replace(tzinfo=None)

                meetings_list.append({
                    "subject": app.Subject,
                    "start": app_start.strftime("%H:%M"),
                    "end": app_end.strftime("%H:%M"),
                    "duration": app.Duration
                })
            except (AttributeError, TypeError):
                continue

        return meetings_list
    
    except Exception as e:
        return f"Błąd Outlook: {str(e)}"

    finally:
        pythoncom.CoUninitialize()
if __name__=="__main__":
    main()