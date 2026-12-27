# Dziennik Archolos

Nieoficjalny czytnik dziennika do polskiej wersji **Kronik Myrtany: Archolos**.
Pokazuje zadania i notatki z zapisu gry. Działa lokalnie, także przy wyłączonej grze.
Nie modyfikuje zapisów i nie wymaga Uniona.

## Uruchomienie

Potrzebujesz Pythona 3.10 lub nowszego z Tkinterem. Program korzysta tylko
z biblioteki standardowej. Otwórz terminal w katalogu zawierającym
`dziennik.py` i `archolos.py`.

### Windows

Zainstaluj [Pythona dla Windows](https://www.python.org/downloads/windows/)
z obsługą Tcl/Tk. W PowerShell uruchom program poniższym poleceniem.

```powershell
py -3 dziennik.py
```

Jeśli korzystasz z polecenia `python` zamiast `py`, wpisz `python dziennik.py`.
Możesz też dwukrotnie kliknąć `dziennik.py`, jeśli Windows otwiera pliki
`.py` za pomocą Pythona.

### Linux

```sh
python3 dziennik.py
```

Jeśli brakuje Tk, na CachyOS lub Arch Linux zainstaluj pakiet
`sudo pacman -S --needed tk`. Na Debianie i Ubuntu użyj
`sudo apt install python3-tk`. Polecenie `python3 -m tkinter` powinno
otworzyć małe okno testowe. Przy problemach z polskimi znakami w wersji
Tk bez obsługi Xft skorzystaj z systemowego Pythona i Tk.

## Czytanie dziennika

1. Czytnik szuka gry w bibliotekach Steam. Jeśli nie znajdzie instalacji,
   kliknij **Wybierz…** i wskaż główny katalog gry z podfolderami
   `Data` i `System`. W Steam otworzysz go przez **Zarządzaj → Przeglądaj pliki lokalne**.
2. **Auto — najnowszy** wybiera najnowszy zapis z trybu standardowego
   i Hardcore. Czytnik co cztery sekundy sprawdza, czy pojawił się nowy zapis.
   Wczytanie starszego sejwa w grze nie zmienia daty jego zapisu.
3. Aby czytać starszy dziennik, wybierz slot z listy **Zapis gry**.
   Wybór pozostaje aktywny po odświeżeniu. Jeśli nadpiszesz ten slot,
   zobaczysz jego nową treść. Usunięcie slotu lub ponowne uruchomienie
   czytnika przywraca tryb Auto.
4. Po lewej rozwiń kategorię i wybierz temat. Wpisy są ułożone od
   najstarszego do najnowszego. Po otwarciu tematu lub zmianie jego treści
   czytnik przewija widok na dół. Tytuł pozostaje widoczny. Odświeżanie
   bez zmian w temacie zachowuje pozycję przewijania.
5. **Eksportuj do TXT** zapisuje wszystkie kategorie w tej samej kolejności
   do wskazanego pliku UTF-8.

Skróty klawiaturowe w oknie czytnika to **Ctrl+O** (folder gry) i **F5**
(odświeżenie dziennika).

## Dane i ograniczenia

- Obsługiwane katalogi to `saves_thechroniclesofmyrtana_motd` oraz
  `saves_thechroniclesofmyrtana_motd_hardcore`. Program pomija katalog
  roboczy `current` i sloty bez pary `SAVEINFO.SAV` oraz `SAVEDAT.SAV`.
- O kolejności decyduje data z nagłówka `SAVEINFO.SAV`. Gdy jej brakuje
  lub jest nieczytelna, program używa daty modyfikacji tego pliku.
- Czytnik dopasowuje identyfikatory z sejwa do polskich tekstów
  w `Data/KM_ScriptsPL.mod`. Format zależy od wersji gry. Jeśli brakuje
  tłumaczenia, zobaczysz identyfikator oraz ostrzeżenie w dolnym pasku.
- Ręcznie wskazany folder gry jest zapamiętywany w `folder.txt` w katalogu
  `%APPDATA%\dziennik-archolos` na Windows lub
  `$XDG_CONFIG_HOME/dziennik-archolos` na Linuksie
  (domyślnie `~/.config/dziennik-archolos`). Usuń ten plik, aby wrócić
  do wykrywania folderu przez Steam.
- Projekt nie zawiera plików gry ani zapisów. Program nie wysyła danych
  przez sieć.

## Testy

`python3 -m unittest -v` uruchamia testy na sztucznych danych. Aby dodać test
okna, ustaw zmienną środowiskową `TEST_GUI=1` i uruchom testy w sesji graficznej.

## Licencja

Kod narzędzia jest dostępny na [licencji MIT](LICENSE). Projekt nie jest
powiązany z twórcami gry.
