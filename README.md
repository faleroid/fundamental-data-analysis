# Guanyuan Air Quality Dashboard

## Set up the environment

Run these commands from the project root (the directory containing `requirements.txt`). Python 3.12 is recommended (the setup was verified with Python 3.12).

### Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run the Streamlit app

Keep the working directory at the project root, then run:

```bash
streamlit run dashboard/dashboard.py
```

The dashboard loads the PRSA dataset from `data/data.csv`, using a path relative to `dashboard/dashboard.py`.
