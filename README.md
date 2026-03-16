# AI Architecture Audit Bots

Eine Sammlung von Python-Skripten für hybride Architektur-Audits, die ein lokales LLM (Ollama mit Qwen 2.5 Coder 32B) zur automatisierten Code-Analyse nutzen. Die generierten Markdown-Reports eignen sich direkt als Quellmaterial für NotebookLM.

## Konzept

Die Bots lesen lokalen Quellcode (Flutter-Frontend und Python-Backend), senden ihn Ordner für Ordner an eine lokale Ollama-Instanz und speichern die Ergebnisse als strukturierte Markdown-Dateien. Jeder Bot hat einen spezialisierten Prüffokus. Die Kombination aus KI-Analyse und anschließender NotebookLM-Auswertung ermöglicht hybride Architektur-Reviews ohne externe Datenweitergabe.

## Die 5 Bots

| Datei | Prüffokus | Zielcode |
|---|---|---|
| `bots/ui_police.py` | Hardcodierte Farben, Magic Numbers im Spacing, Inline-Typography | Flutter (`lib/`) |
| `bots/frontend_digger.py` | Fat Widgets, State-Management-Qualität, Ladezustände, Optimistic UI | Flutter (`lib/`) |
| `bots/network_mapper.py` | Kartierung aller API-Calls und State-Änderungen (kein Werturteil) | Flutter (`lib/`) |
| `bots/backend_auditor.py` | Clean Architecture (Schichtentrennung), N+1 Queries, Blocking I/O | Python-Backend |
| `bots/business_logic_bot.py` | Extraktion der reinen Fachlogik als Domain Blueprint für Product Owner | Python-Backend |

## Voraussetzungen

- Python 3.9+
- [Ollama](https://ollama.com) läuft lokal mit dem Modell `qwen2.5-coder:32b` (oder einem anderen konfigurierten Modell)

## Installation

```bash
# Repository klonen
git clone <repo-url>
cd ai-architecture-audit-bots

# Abhängigkeiten installieren
pip install -r requirements.txt

# Konfiguration anlegen
cp .env.example .env
```

## Konfiguration

Öffne die `.env`-Datei und trage deine lokalen Pfade ein:

```dotenv
# Pfad zum lib/-Ordner deiner Flutter-App
FRONTEND_SOURCE_DIR=/absoluter/pfad/zu/deiner/flutter_app/lib

# Pfad zum Quellcode-Verzeichnis deines Python-Backends
BACKEND_SOURCE_DIR=/absoluter/pfad/zu/deinem/python_backend/src

# Basis-Ausgabeordner für alle generierten Reports
DOKU_BASE_DIR=/absoluter/pfad/zum/ausgabe-ordner

# Ollama-Modell und API-URL
OLLAMA_MODEL=qwen2.5-coder:32b
OLLAMA_API_URL=http://localhost:11434/api/generate
```

Die Bots legen innerhalb von `DOKU_BASE_DIR` automatisch folgende Struktur an:

```
DOKU_BASE_DIR/
├── 01_Backend/
│   ├── clean_architecture/
│   └── performance/
├── 02_Frontend/
│   ├── Design_Police/
│   ├── NotebookLM_Audits/
│   └── Network_Police/
└── 03_Business_Logic/
```

## Verwendung

Jeden Bot separat aufrufen:

```bash
# Flutter UI auf Design-System-Verstöße prüfen
python bots/ui_police.py

# Flutter-Architektur tiefgehend analysieren
python bots/frontend_digger.py

# API-Calls und State-Flow kartieren
python bots/network_mapper.py

# Python-Backend auf Clean Architecture und Performance prüfen
python bots/backend_auditor.py

# Fachlogik als Domain Blueprint extrahieren
python bots/business_logic_bot.py
```

Bereits analysierte Ordner werden automatisch übersprungen (Skip-Logik). Ein erneuter Lauf analysiert nur neue oder noch nicht verarbeitete Ordner.

## Hinweis zur Laufzeit

Das Modell `qwen2.5-coder:32b` ist rechenintensiv. Je nach Hardware und Projektgröße können einzelne Läufe mehrere Stunden dauern. Die Timeouts in den Bots sind auf 5 bis 15 Minuten pro Ordner ausgelegt.
