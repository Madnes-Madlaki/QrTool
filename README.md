# QR Studio

Type a URL, press **Generate**, then **Save PNG…** and pick a folder.

## Windows: no installation needed

Double-click `QR Studio.exe`. To rebuild it after changing the code, run
`build_windows.bat` on a PC with Python installed.

## Run from source

Needs Python 3.9 or newer.

Windows (PowerShell or Command Prompt):

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python app.py

macOS / Linux:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python app.py

If you see "No module named tkinter": on Ubuntu/Debian run
`sudo apt install python3-tk`; with Homebrew run `brew install python-tk`.
