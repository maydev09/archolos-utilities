# Archolos Utilities

Nieoficjalne narzędzia do polskiej wersji gry **Kroniki Myrtany: Archolos**.

| Narzędzie | Opis |
|---|---|
| [Dziennik Archolos](#dziennik-archolos) | Czyta dziennik zadań z zapisów gry |

## Dziennik Archolos

Zadania i notatki z Twojego zapisu w osobnym oknie, bez włączania gry.

- Sam znajduje grę zainstalowaną przez Steam i wczytuje najnowszy zapis.
- Odświeża się, gdy zapiszesz grę.
- Obsługuje tryb standardowy i Hardcore.
- Eksportuje cały dziennik do pliku TXT.
- Tylko odczytuje zapisy, niczego w nich nie zmienia. Nie wymaga Uniona
  i nie łączy się z internetem.

### Pobieranie

Najnowszą wersję znajdziesz w zakładce
[Releases](https://github.com/maydev09/archolos-utilities/releases/latest).
Niczego nie trzeba instalować.

**Windows:** pobierz `ArcholosJournal.exe` i uruchom. Jeśli pojawi się
ostrzeżenie SmartScreen, wybierz **Więcej informacji → Uruchom mimo to**.
Windows pokazuje je, bo program nie jest podpisany cyfrowo.

**Linux:** pobierz `ArcholosJournal.AppImage`, nadaj mu prawo do uruchamiania
i otwórz.

```sh
chmod +x ArcholosJournal.AppImage
./ArcholosJournal.AppImage
```

Potrzebujesz 64-bitowego systemu.

### Skąd wiadomo, że plik powstał z tego kodu?

Pliki buduje i publikuje GitHub Actions, a nie autor na swoim komputerze.
Od wersji 1.0.1 każdy plik ma też
[poświadczenie](https://github.com/maydev09/archolos-utilities/attestations)
z podpisem, który wiąże go z tym repozytorium i konkretnym commitem.
Sprawdzisz je za pomocą [GitHub CLI](https://cli.github.com/):

```sh
gh attestation verify ArcholosJournal.exe --repo maydev09/archolos-utilities
```

Dla wersji na Linuksa podaj `ArcholosJournal.AppImage`. Podmieniony plik nie
przejdzie sprawdzenia. Poświadczenie mówi, skąd pochodzi plik, a sam kod możesz
przejrzeć w tym repozytorium.

### Jak używać

1. Uruchom program. Jeśli nie znajdzie gry, kliknij **Wybierz…** i wskaż jej
   główny folder, czyli ten z podfolderami `Data` i `System`. W Steam otworzysz
   go przez **Zarządzaj → Przeglądaj pliki lokalne**.
2. Po lewej wybierz zadanie lub notatkę. Najnowszy wpis jest na dole.
3. Domyślnie widzisz najnowszy zapis. Starszy wybierzesz z listy **Zapis gry**,
   a pozycja **Auto** wraca do najnowszego.
4. **Eksportuj do TXT** zapisuje cały dziennik do pliku.

Skróty: **F5** odświeża dziennik, **Ctrl+O** otwiera wybór folderu gry.

### Gdy coś nie działa

- **Nowy zapis się nie pojawia.** Program sprawdza zapisy co cztery sekundy.
  Upewnij się, że na liście **Zapis gry** jest wybrane **Auto**.
- **Wczytałem w grze starszy zapis, a widzę inny.** Tryb Auto wybiera zapis
  o najnowszej dacie, a nie ten, który jest wczytany w grze. Wskaż go na liście.
- **Zamiast tekstu widać nazwy typu `LOG_…`.** Program nie znalazł tekstu
  w plikach gry. Mogła się zmienić wersja gry.
- **AppImage się nie otwiera.** Uruchom go z opcją `--appimage-extract-and-run`.

Coś innego? [Zgłoś problem](https://github.com/maydev09/archolos-utilities/issues).

## Dla deweloperów

Kod wymaga Pythona 3.10 lub nowszego z Tkinterem. Nie ma innych zależności.

```sh
git clone https://github.com/maydev09/archolos-utilities.git
cd archolos-utilities
python3 archolos_journal.py
```

Na Windows użyj `py -3` zamiast `python3`. Jeśli na Linuksie brakuje Tkintera,
zainstaluj pakiet `tk` (Arch, CachyOS) lub `python3-tk` (Debian, Ubuntu).

| Plik | Zawartość |
|---|---|
| `archolos_journal.py` | Okno programu |
| `archolos_saves.py` | Wykrywanie gry, odczyt zapisów i eksport |
| `test_archolos_journal.py` | Testy na sztucznych danych |
| `tools/` | Budowanie i test gotowego programu |

### Testy

```sh
python3 -m unittest -v
```

Zmienna środowiskowa `TEST_GUI=1` włącza także testy okna.

### Budowanie

```sh
python3 -m pip install -r requirements-build.txt
python3 tools/build.py
```

Polecenia najlepiej uruchomić w środowisku wirtualnym. Wynik trafia do `dist/`:
na Windows powstaje EXE, na Linuksie AppImage. AppImage zbudowany lokalnie może
nie działać na starszych dystrybucjach, dlatego wydania buduje GitHub Actions
na Ubuntu 22.04. Wypchnięcie tagu, np. `v1.2.3`, uruchamia testy, podpisuje
pliki poświadczeniem i publikuje nowe wydanie.

### Jak działa odczyt

- Zapisy pochodzą z katalogów `saves_thechroniclesofmyrtana_motd`
  i `saves_thechroniclesofmyrtana_motd_hardcore`. Katalog `current` jest pomijany.
- O kolejności zapisów decyduje data z `SAVEINFO.SAV`, a w razie jej braku data
  modyfikacji pliku.
- Dziennik w `SAVEDAT.SAV` zawiera głównie identyfikatory. Ich polskie teksty
  program bierze z `Data/KM_ScriptsPL.mod`.
- Ręcznie wybrany folder gry jest zapisany w `game_folder.txt`
  w `%APPDATA%\archolos-journal` lub `~/.config/archolos-journal`. Usunięcie
  pliku przywraca wykrywanie przez Steam.

## Licencja

Kod jest dostępny na [licencji MIT](LICENSE). Projekt nie jest powiązany
z twórcami gry i nie zawiera jej plików.
