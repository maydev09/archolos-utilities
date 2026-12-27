# Archolos Utilities

Nieoficjalne narzędzia do polskiej wersji **Kronik Myrtany: Archolos**.

| Narzędzie | Do czego służy |
|---|---|
| **Dziennik Archolos** (`ArcholosJournal`) | Czytanie dziennika zadań z zapisów gry |

Na razie to jedyne narzędzie w zestawie. Dalsza część opisu dotyczy dziennika.

## Dziennik Archolos

Pokazuje zadania i notatki z zapisu gry. Działa lokalnie, także przy wyłączonej grze.
Nie modyfikuje zapisów i nie wymaga Uniona.

## Gotowe pliki

Opublikowane wydania zawierają gotowy program w zakładce **Releases**
repozytorium. Nie wymagają instalacji Pythona.

- **Windows x64:** uruchom `ArcholosJournal.exe`. Plik nie jest podpisany
  cyfrowo, więc przy pierwszym uruchomieniu Windows może pokazać ostrzeżenie
  SmartScreen.
- **Linux x86_64:** nadaj plikowi prawo do uruchamiania i otwórz go.

  ```sh
  chmod +x ArcholosJournal.AppImage
  ./ArcholosJournal.AppImage
  ```

  Jeśli system nie obsługuje FUSE, dodaj opcję `--appimage-extract-and-run`.

Plik `SHA256SUMS` zawiera sumy kontrolne obu programów.

## Uruchomienie z kodu

Potrzebujesz Pythona 3.10 lub nowszego z Tkinterem. Program korzysta tylko
z biblioteki standardowej. Pobierz całe repozytorium i otwórz terminal
w katalogu zawierającym `archolos_journal.py` i `archolos_saves.py`. Folder `packaging`
zawiera ikonę okna. Bez niego czytnik działa, ale z domyślną ikoną.

### Windows

Zainstaluj [Pythona dla Windows](https://www.python.org/downloads/windows/)
z obsługą Tcl/Tk. W PowerShell uruchom program poniższym poleceniem.

```powershell
py -3 archolos_journal.py
```

Jeśli korzystasz z polecenia `python` zamiast `py`, wpisz `python archolos_journal.py`.
Możesz też dwukrotnie kliknąć `archolos_journal.py`, jeśli Windows otwiera pliki
`.py` za pomocą Pythona.

### Linux

```sh
python3 archolos_journal.py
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
   bez zmian w temacie zachowuje pozycję przewijania. Jeśli gra jest akurat
   w trakcie zapisu, czytnik zostawia poprzedni widok i ponawia odczyt.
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
- Ręcznie wskazany folder gry jest zapamiętywany w `game_folder.txt` w katalogu
  `%APPDATA%\archolos-journal` na Windows lub
  `$XDG_CONFIG_HOME/archolos-journal` na Linuksie
  (domyślnie `~/.config/archolos-journal`). Usuń ten plik, aby wrócić
  do wykrywania folderu przez Steam.
- Projekt nie zawiera plików gry ani zapisów. Program nie wysyła danych
  przez sieć.

## Testy

`python3 -m unittest -v` uruchamia testy na sztucznych danych. Aby dodać test
okna, ustaw zmienną środowiskową `TEST_GUI=1` i uruchom testy w sesji graficznej.

## Budowanie

Program buduje się na systemie, na którym ma działać. W środowisku wirtualnym
z Tkinterem zainstaluj zależności i uruchom skrypt. Wynik trafi do `dist`.

```sh
python -m pip install -r requirements-build.txt
python tools/build.py
```

Na Linuksie skrypt pobiera narzędzia AppImage i sprawdza ich sumy SHA-256.
AppImage wymaga glibc co najmniej tak nowego, jak w systemie, na którym powstał.
Plik do udostępniania najlepiej więc budować na starszej dystrybucji. Workflow
`.github/workflows/release.yml` używa Ubuntu 22.04 i publikuje wydanie
po wypchnięciu tagu w formacie `v1.2.3`.

## Licencja

Kod narzędzia jest dostępny na [licencji MIT](LICENSE). Projekt nie jest
powiązany z twórcami gry.
