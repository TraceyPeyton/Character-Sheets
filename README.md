# Character Sheet Workshop

Local Flask app for editing `assets/Rebecca_and_the_Rats_of_Bangor_Character_Compendium.md`, regenerating the printable character sheets, and previewing the result.

The repository is self-contained: the Markdown compendium, generator, and generated printable HTML live under `assets/`.

## Run

```powershell
cd C:\jh\story\webapp
.\.venv\Scripts\python.exe run.py
```

Open http://127.0.0.1:5000.

## Setup from scratch

```powershell
git clone https://github.com/TraceyPeyton/Character-Sheets.git
cd Character-Sheets
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

## Publish static pages

GitHub Pages uses the `gh-pages` branch. The Flask editor remains on `main`; the published site is a static export of `assets/Character_Sheets_Printable.html`.
