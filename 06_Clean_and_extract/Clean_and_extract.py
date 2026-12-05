import os
import pandas as pd
import re
from clean_script import clean_and_extract_tables

def clean_and_extract_tables(folder_path):
    print("\n--- Rozpoczynam czyszczenie, zliczanie i budowanie macierzy ---")
    
    baza_kodow = {}
    globalna_lista_tabel = set()
    
    pliki = [f for f in os.listdir(folder_path) if f.endswith(".sql")]
    
    for plik in pliki:
        sciezka_pliku = os.path.join(folder_path, plik)
        nazwa_obiektu = os.path.splitext(plik)[0]
        
        try:
            with open(sciezka_pliku, "r", encoding="utf-8", errors="ignore") as f:
                kod_sql = f.read()
                
            kod_bez_komentarzy = re.sub(r"--.*?\n", "\n", kod_sql)
            kod_bez_komentarzy = re.sub(r"/\*.*?\*/", "", kod_bez_komentarzy, flags=re.DOTALL)
            
            with open(sciezka_pliku, "w", encoding="utf-8") as f:
                f.write(kod_bez_komentarzy)
                
            kod_czysty_upper = kod_bez_komentarzy.upper()
            baza_kodow[nazwa_obiektu] = kod_czysty_upper
            
            pattern = r"(?:FROM|JOIN)\s+([\[\]\w\.]+)"
            znalezione_tabele = re.findall(pattern, kod_czysty_upper)
            
            for tabela in znalezione_tabele:
                czysta_nazwa = tabela.replace("[", "").replace("]", "").strip()
                if czysta_nazwa and czysta_nazwa not in ["SELECT", "VALUES", "INSERT", "UPDATE", "DELETE"]:
                    globalna_lista_tabel.add(czysta_nazwa)
                    
        except Exception as e:
            print(f"Błąd przetwarzania tekstu w pliku {plik}: {e}")
            continue

    posortowane_tabele = sorted(list(globalna_lista_tabel))
    
    macierz_data = {
        "Unikalna_Tabela": posortowane_tabele,
        "Liczba_Wystapien_Lacznie": []
    }
    
    for nazwa_obiektu in baza_kodow.keys():
        macierz_data[nazwa_obiektu] = []

    for tabela in posortowane_tabele:
        licznik_tabeli = 0
        for nazwa_obiektu, czysty_kod in baza_kodow.items():
            if tabela in czysty_kod:
                macierz_data[nazwa_obiektu].append(1)
                licznik_tabeli += 1
            else:
                macierz_data[nazwa_obiektu].append(0)
        macierz_data["Liczba_Wystapien_Lacznie"].append(licznik_tabeli)

    df_macierz = pd.DataFrame(macierz_data)
    kolumny = ["Unikalna_Tabela", "Liczba_Wystapien_Lacznie"] + [k for k in df_macierz.columns if k not in ["Unikalna_Tabela", "Liczba_Wystapien_Lacznie"]]
    df_macierz = df_macierz[kolumny]
    df_macierz = df_macierz.sort_values(by="Liczba_Wystapien_Lacznie", ascending=False)
    
    sciezka_excel = os.path.join(folder_path, "_MACIERZ_ZALEZNOSCI_HURTOWNI.xlsx")
    df_macierz.to_excel(sciezka_excel, index=False)
    
    print(f"\nSukces! Utworzono plik Excel: {sciezka_excel}")