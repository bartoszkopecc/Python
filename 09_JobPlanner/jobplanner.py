import os
import customtkinter as ctk
import win32com.client  # Biblioteka do komunikacji z Outlookiem
from jira import JIRA
from dotenv import load_dotenv
from datetime import datetime, timedelta

# Wczytanie zmiennych środowiskowych z pliku .env
load_dotenv()

# Ustawienia wyglądu aplikacji
ctk.set_appearance_mode("System")  # Adaptacja do trybu Windows (Dark/Light) [3]
ctk.set_default_color_theme("blue")  # Motyw kolorystyczny [3]

class JobPlanner(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Konfiguracja głównego okna (odpowiednik właściwości UserForm)
        self.title("Jira & Outlook Day Planner")
        self.geometry("1100x650")
        
        # Stałe budżetu czasu (w minutach)
        self.MAX_MINUT = 420  # 7 godzin (8h - 30m obiad - 30m planowanie)
        self.zaplanowane_minuty = 0

        # --- UKŁAD OKNA (Grid) ---
        # Dzielimy okno na 2 kolumny (lewa i prawa) oraz dół na podsumowanie
        self.grid_columnconfigure(0, weight=1, uniform="group1")
        self.grid_columnconfigure(1, weight=1, uniform="group1")
        self.grid_rowconfigure(0, weight=1)  # Górna część na listy
        self.grid_rowconfigure(1, weight=0)  # Dolna część na podsumowanie

        # ================= LEWA KOLUMNA: JIRA =================
        self.lewy_kontener = ctk.CTkFrame(self)
        self.lewy_kontener.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        
        self.label_jira = ctk.CTkLabel(self.lewy_kontener, text="Zadania z JIRA (Do zaplanowania)", font=ctk.CTkFont(size=16, weight="bold"))
        self.label_jira.pack(pady=10)

        # Kontener na listę zadań z Jiry
        self.lista_box_jira = ctk.CTkScrollableFrame(self.lewy_kontener)
        self.lista_box_jira.pack(fill="both", expand=True, padx=10, pady=5)

        # Pobranie konfiguracji Jiry bezpiecznie z os.environ
        self.JIRA_SERVER = os.getenv("JIRA_SERVER")
        self.JIRA_USER = os.getenv("JIRA_USER")
        self.JIRA_TOKEN = os.getenv("JIRA_TOKEN")

        # ================= PRAWA KOLUMNA: PLAN NA DZIŚ =================
        self.prawy_kontener = ctk.CTkFrame(self)
        self.prawy_kontener.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        
        self.label_plan = ctk.CTkLabel(self.prawy_kontener, text="Twój Plan na dziś", font=ctk.CTkFont(size=16, weight="bold"))
        self.label_plan.pack(pady=10)

        self.lista_box_plan = ctk.CTkScrollableFrame(self.prawy_kontener)
        self.lista_box_plan.pack(fill="both", expand=True, padx=10, pady=5)

        # Wiersze techniczne (Obiad i Planowanie) dodane na stałe
        self.dodaj_staly_blok("Poranne planowanie", "30 min")
        self.dodaj_staly_blok("Przerwa obiadowa", "30 min")

        # Słownik do przechowywania pól tekstowych z czasem, aby móc je potem zsumować
        self.pola_czasu = {}

        # ================= DOLNY PANEL: PODSUMOWANIE =================
        self.dolny_kontener = ctk.CTkFrame(self, height=80)
        self.dolny_kontener.grid(row=1, column=0, columnspan=2, padx=15, pady=15, sticky="ew")
        
        self.label_status = ctk.CTkLabel(self.dolny_kontener, text="Zaplanowano: 0 / 7.0 godz (Zostało: 7.0 godz)", font=ctk.CTkFont(size=14))
        self.label_status.pack(side="left", padx=20)

        self.btn_generuj = ctk.CTkButton(self.dolny_kontener, text="Generuj dzień (Jira & Outlook)", state="disabled", command=self.zatwierdz_plan)
        self.btn_generuj.pack(side="right", padx=20, pady=10)

        # Uruchomienie pobierania zadań
        self.pobierz_zadania_z_jira()

    # --- FUNKCJE LOGICZNE INTERFEJSU ---
    def pobierz_zadania_z_jira(self):
            """Łączy się z API Jiry przy użyciu danych z .env i pobiera aktywne zadania"""
            # Prosta walidacja czy zmienne w .env w ogóle istnieją
            if not all([self.JIRA_SERVER, self.JIRA_USER, self.JIRA_TOKEN]):
                lbl_error = ctk.CTkLabel(self.lista_box_jira, text="Błąd: Brak danych w pliku .env!", text_color="#e74c3c")
                lbl_error.pack(pady=20)
                return

            try:
                # Autoryzacja w systemie Jira
                jira_conn = JIRA(server=self.JIRA_SERVER, basic_auth=(self.JIRA_USER, self.JIRA_TOKEN))
                
                #jira_options = {'server': self.JIRA_SERVER}
                #jira_conn = JIRA(options=jira_options, basic_auth=(self.JIRA_USER, self.JIRA_TOKEN))

                # Zapytanie JQL: szukamy otwartych zadań przypisanych do zalogowanego użytkownika
                jql_query = "assignee = currentUser() AND status NOT IN (Closed, Done, Resolved)"
                issues = jira_conn.search_issues(jql_query, maxResults=50)
                
                if not issues:
                    lbl_brak = ctk.CTkLabel(self.lista_box_jira, text="Brak aktywnych zadań w JIRA!", text_color="gray")
                    lbl_brak.pack(pady=20)
                    return

                # Generowanie przycisków na liście z prawdziwych ticketów
                for issue in issues:
                    tekst_przycisku = f"{issue.key}: {issue.fields.summary}"
                    
                    btn = ctk.CTkButton(
                        self.lista_box_jira, 
                        text=tekst_przycisku, 
                        fg_color="#2c3e50", 
                        anchor="w", 
                        command=lambda z=tekst_przycisku: self.dodaj_do_planu(z)
                    )
                    btn.pack(fill="x", padx=5, pady=5)
                    
            except Exception as e:
                lbl_error = ctk.CTkLabel(self.lista_box_jira, text=f"Błąd połączenia z JIRA", text_color="#e74c3c")
                lbl_error.pack(pady=20)
                print(f"Pełny błąd logowania do Jira: {e}")

    def aktualizuj_licznik_czasu(self):
        suma_minut = 0
        for klucz, input_field in self.pola_czasu.items():
            wartosc = input_field.get()
            if wartosc.isdigit():
                suma_minut += int(wartosc)
        
        self.zaplanowane_minuty = suma_minut
        godziny = suma_minut / 60
        zostalo_godzin = (self.MAX_MINUT - suma_minut) / 60

        self.label_status.configure(text=f"Zaplanowano: {godziny:.1f} / 7.0 godz (Zostało: {zostalo_godzin:.1f} godz)")

        if 0 < self.zaplanowane_minuty <= self.MAX_MINUT:
            self.btn_generuj.configure(state="normal", fg_color="#1f538d")
            self.label_status.configure(text_color="white")
        elif self.zaplanowane_minuty > self.MAX_MINUT:
            self.btn_generuj.configure(state="disabled", fg_color="gray")
            self.label_status.configure(text_color="#e74c3c")
        else:
            self.btn_generuj.configure(state="disabled")

    def dodaj_staly_blok(self, nazwa, czas_str):
        """Dodaje do kalendarza niezmienny blok jak obiad czy planowanie"""
        wiersz = ctk.CTkFrame(self.lista_box_plan, fg_color="#27ae60")
        wiersz.pack(fill="x", padx=5, pady=3)
        lbl = ctk.CTkLabel(wiersz, text=f"🔒 {nazwa} ({czas_str})", text_color="white")
        lbl.pack(side="left", padx=10, pady=5)

    def dodaj_do_planu(self, nazwa_zadania):
        """Przenosi zadanie z lewej kolumny do prawej i dodaje pole na czas"""
        if nazwa_zadania in self.pola_czasu:
            return # Zadanie już jest zaplanowane

        wiersz = ctk.CTkFrame(self.lista_box_plan)
        wiersz.pack(fill="x", padx=5, pady=3)

        lbl = ctk.CTkLabel(wiersz, text=nazwa_zadania[:30] + "...") # Skracanie tekstu
        lbl.pack(side="left", padx=5, pady=5)

        btn_usun = ctk.CTkButton(
            wiersz, 
            text="✕", 
            width=25, 
            height=25,
            fg_color="#c0392b", 
            hover_color="#e74c3c",
            command=lambda: self.usun_z_planu(nazwa_zadania, wiersz)
        )
        btn_usun.pack(side="right", padx=5, pady=5)

        # Pole wejściowe na minuty (odpowiednik TextBox)
        input_czas = ctk.CTkEntry(wiersz, width=60, placeholder_text="min")
        input_czas.pack(side="right", padx=5, pady=5)
        
        # Bindowanie zdarzenia: każde wpisanie znaku przelicza czas na żywo
        input_czas.bind("<KeyRelease>", lambda event: self.aktualizuj_licznik_czasu())
        
        # Zapisujemy referencję do pola tekstowego
        self.pola_czasu[nazwa_zadania] = input_czas

    def aktualizuj_licznik_czasu(self):
        """Sumuje minuty z pól tekstowych i waliduje limit 7 godzin"""
        suma_minut = 0
        
        for klucz, input_field in self.pola_czasu.items():
            wartosc = input_field.get()
            if wartosc.isdigit(): # Sprawdzenie czy użytkownik wpisał liczbę
                suma_minut += int(wartosc)
        
        self.zaplanowane_minuty = suma_minut
        godziny = suma_minut / 60
        zostalo_godzin = (self.MAX_MINUT - suma_minut) / 60

        # Aktualizacja tekstu na dole
        self.label_status.configure(text=f"Zaplanowano: {godziny:.1f} / 7.0 godz (Zostało: {zostalo_godzin:.1f} godz)")

        # Walidacja: jeśli przekroczysz limit lub masz 0 minut, przycisk jest zablokowany
        if 0 < self.zaplanowane_minuty <= self.MAX_MINUT:
            self.btn_generuj.configure(state="normal", fg_color="#1f538d")
            self.label_status.configure(text_color="white")
        elif self.zaplanowane_minuty > self.MAX_MINUT:
            self.btn_generuj.configure(state="disabled", fg_color="gray")
            self.label_status.configure(text_color="#e74c3c") # Zmiana koloru na czerwony przy przekroczeniu limitu
        else:
            self.btn_generuj.configure(state="disabled")

    def zatwierdz_plan(self):
        """Generuje spotkania w kalendarzu Outlooka oraz aktualizuje czas w JIRA"""
        try:
            # 1. Inicjalizacja połączenia z Outlookiem
            outlook = win32com.client.Dispatch("Outlook.Application")
            
            # Pobieramy dzisiejszą datę i ustawiamy start pracy na 08:30
            dzis = datetime.now()
            aktualny_czas = datetime(dzis.year, dzis.month, dzis.day, 8, 30)

            # Połączenie z Jirą do wysłania czasu (wykorzystujemy istniejące połączenie)
            jira_options = {'server': self.JIRA_SERVER}
            jira_conn = JIRA(options=jira_options, basic_auth=(self.JIRA_USER,self.JIRA_TOKEN))

            print("Rozpoczynam generowanie planu dnia w Outlooku...")

            # --- A. DODANIE PORANNEGO PLANOWANIA ---
            self.stworz_wydarzenie_outlook(outlook, "🔒 Poranne planowanie", aktualny_czas, 30)
            aktualny_czas += timedelta(minutes=30) # Przesuwamy zegar o 30 minut

            # Flaga, aby dodać obiad tylko raz, np. po 3 godzinach pracy (ok. 12:00)
            obiad_dodany = False
            przepracowane_minuty = 0

            # --- B. DODAWANIE ZADAŃ Z JIRY ---
            for nazwa_zadania, input_field in self.pola_czasu.items():
                minuty = input_field.get()
                if not minuty.isdigit() or int(minuty) <= 0:
                    continue # Pomijamy, jeśli czas jest błędny lub pusty
                
                czas_zadania = int(minuty)

                # Inteligentny obiad: jeśli minęło 180 min pracy (3h) i jeszcze nie jedliśmy
                if przepracowane_minuty >= 180 and not obiad_dodany:
                    self.stworz_wydarzenie_outlook(outlook, "🍔 Przerwa obiadowa", aktualny_czas, 30)
                    aktualny_czas += timedelta(minutes=30)
                    obiad_dodany = True

                # Dodajemy zadanie z Jiry do kalendarza
                self.stworz_wydarzenie_outlook(outlook, f"[JIRA] {nazwa_zadania}", aktualny_czas, czas_zadania)
                
                # --- C. AKTUALIZACJA POLA W JIRA (Oryginalna estymacja) ---
                try:
                    # Wyciągamy sam klucz zadania (np. PROJ-123) z pełnej nazwy
                    issue_key = nazwa_zadania.split(":")[0].strip()
                    issue = jira_conn.issue(issue_key)
                    
                    # Konwertujemy minuty na format akceptowany przez Jira (np. "90m")
                    format_czasu_jira = f"{czas_zadania}m"
                    issue.update(fields={'timetracking': {'originalEstimate': format_czasu_jira}})
                    print(f"Pomyślnie zaktualizowano czas w JIRA dla {issue_key}")
                except Exception as jira_err:
                    print(f"Nie udało się zapisać czasu w JIRA dla {nazwa_zadania}: {jira_err}")

                # Przesuwamy czas i licznik dla kolejnego zadania
                aktualny_czas += timedelta(minutes=czas_zadania)
                przepracowane_minuty += czas_zadania

            # --- D. WPISANIE OBIADU NA KOŃCU (jeśli dzień był krótszy niż 3 godziny) ---
            if not obiad_dodany:
                self.stworz_wydarzenie_outlook(outlook, "🍔 Przerwa obiadowa", aktualny_czas, 30)

            # Sukces - informujemy użytkownika
            self.label_status.configure(text="🎉 Plan wygenerowany w Outlooku i JIRA!", text_color="#27ae60")
            self.btn_generuj.configure(state="disabled")

        except Exception as e:
            self.label_status.configure(text="❌ Błąd podczas generowania planu!", text_color="#e74c3c")
            print(f"Pełny błąd Outlook/Wszystko: {e}")

    def stworz_wydarzenie_outlook(self, outlook_app, temat, start_time, czas_trwania_min):
        """Pomocnicza funkcja tworząca pojedynczy wpis w kalendarzu Outlooka"""
        # 1 = olAppointmentItem (typ obiektu: Spotkanie/Wydarzenie)
        appointment = outlook_app.CreateItem(1) 
        appointment.Subject = temat
        appointment.Start = start_time.strftime("%Y-%m-%d %H:%M")
        appointment.Duration = czas_trwania_min
        appointment.ReminderSet = False  # Wyłączamy wyskakujące przypomnienia, żeby nie drażniły
        appointment.Save()


#=== Clear terminal window ===#
def clear_terminal():
    os.system('cls' if os.name=='nt' else 'clear')

if __name__ == "__main__":
    clear_terminal()
    app = JobPlanner()
    app.mainloop() # Uruchomienie pętli aplikacji (odpowiednik UserForm.Show)