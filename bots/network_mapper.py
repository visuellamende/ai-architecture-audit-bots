"""Network Mapper – Flutter API-Call & State-Flow Kartograph.

Kartiert systematisch alle Netzwerkaufrufe und State-Änderungen im Flutter-Frontend.
Kein Werturteil – reines Protokoll für eine spätere globale Auswertung in NotebookLM.
"""

import os
import json
import time
import urllib.request
from dotenv import load_dotenv

load_dotenv()

# --- KONFIGURATION (via .env) ---
BASE_SOURCE_DIR = os.getenv("FRONTEND_SOURCE_DIR", "")
DOKU_DIR = os.path.join(os.getenv("DOKU_BASE_DIR", "output"), "02_Frontend", "Network_Police")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:32b")
OLLAMA_API = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")

IGNORE_DIRS = [".dart_tool", "build", "ios", "android", "web", "macos", "windows", "linux", ".git"]
IGNORE_EXTENSIONS = [".g.dart", ".freezed.dart", ".part.dart"]

os.makedirs(DOKU_DIR, exist_ok=True)

MANIFEST = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Herausragende UX durch absolute Minimierung von Ladezeiten ("Snappy").
ARCHITEKTUR-ZIEL: Single Source of Truth im Frontend. Daten werden EINMAL geladen, im State (Cache) gehalten und von allen UI-Komponenten geteilt.
"""


def get_leaf_directories():
    """Findet rekursiv alle Ordner, die tatsächlichen Dart-Code enthalten.

    Returns:
        list[str]: Absolute Pfade zu Ordnern mit gültigen .dart-Dateien.
    """
    if not os.path.exists(BASE_SOURCE_DIR):
        print(f"❌ ALARM: Der Pfad '{BASE_SOURCE_DIR}' existiert nicht!")
        return []

    target_dirs = []
    for root, dirs, files in os.walk(BASE_SOURCE_DIR):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
        valid_files = [
            f for f in files
            if f.endswith(".dart") and not any(f.endswith(ext) for ext in IGNORE_EXTENSIONS)
        ]
        if valid_files:
            target_dirs.append(root)
    return target_dirs


def read_folder_code(folder_path):
    """Liest und konkateniert alle gültigen .dart-Dateien eines Ordners.

    Args:
        folder_path (str): Absoluter Pfad zum zu lesenden Ordner.

    Returns:
        str: Zusammengeführter Quellcode aller Dart-Dateien.
    """
    combined_code = ""
    for file in os.listdir(folder_path):
        if file.endswith(".dart") and not any(file.endswith(ext) for ext in IGNORE_EXTENSIONS):
            path = os.path.join(folder_path, file)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    combined_code += f"\n\n# --- DATEI: {file} ---\n{f.read()}"
            except Exception as e:
                print(f"⚠️ Konnte Datei {file} nicht lesen: {e}")
    return combined_code


def ask_ollama(prompt_text, code_context):
    """Sendet einen Prompt mit Code-Kontext an die Ollama API.

    Args:
        prompt_text (str): Der System-/Aufgaben-Prompt.
        code_context (str): Der zu analysierende Quellcode.

    Returns:
        str: Die generierte Antwort oder eine Fehlermeldung.
    """
    full_prompt = f"{prompt_text}\n\nHIER IST DER CODE:\n{code_context}"
    payload = {
        "model": MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.0,
            "top_p": 0.1,
            "num_ctx": 16384
        }
    }

    req = urllib.request.Request(
        OLLAMA_API,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=900) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "Fehler in der API-Antwort.")
    except Exception as e:
        return f"❌ API Fehler/Timeout: {str(e)}"


PROMPT_NETWORK_MAPPING = f"""
DU BIST EIN NEUTRALER DATENFLUSS-KARTOGRAPH FÜR FLUTTER-ARCHITEKTUR.
ANTWORTE ZWINGEND AUF DEUTSCH.

{MANIFEST}

AUFGABE:
Analysiere diesen spezifischen Flutter-Code-Ausschnitt. Dein Ziel ist es NICHT, Fehler zu finden. Dein Ziel ist es, ein präzises Protokoll aller API-Aufrufe und State-Veränderungen für eine spätere, globale Auswertung zu erstellen.

EXTRAHIERE EXAKT DIESE 3 FAKTEN (falls vorhanden):
1. Endpunkte & API-Calls: Welche spezifischen Endpunkte, Repositories oder Services werden aufgerufen? (z.B. `fetchSpaces()`, `GET /user`, `SpaceRepository.getMembers`).
2. Auslöser (Trigger): WANN genau passiert dieser Aufruf? (z.B. im `initState` von Widget X, im `onTap` von Button Y, oder in einem Background-Isolate).
3. State-Speicherort (Wo landen die Daten?): Werden die Daten nur in einer lokalen Variable (`setState`) gehalten, oder fließen sie in einen globalen State-Manager (Riverpod, Provider, Bloc)?

NO-BS-REGEL:
Schreibe keine Prosa. Liste die Fakten trocken und präzise auf. Nenne immer die exakten Klassen- und Methodennamen.
Wenn in diesem Ordner absolut keine Netzwerkanfragen oder State-Speicherungen stattfinden, schreibe AUSSCHLIESSLICH: "📭 Keine API-Calls oder State-Veränderungen in diesem Modul."
"""


if __name__ == "__main__":
    if not BASE_SOURCE_DIR:
        print("❌ FRONTEND_SOURCE_DIR ist nicht in der .env gesetzt. Abbruch.")
        exit(1)

    folders = get_leaf_directories()
    print(f"📡 Starte Network-Traffic-Cop für {len(folders)} Flutter-Ordner...\n")

    for folder in folders:
        rel_path = os.path.relpath(folder, BASE_SOURCE_DIR)
        safe_name = rel_path.replace(os.sep, "_").replace(".", "_")
        out_path = os.path.join(DOKU_DIR, f"network_police_{safe_name}.md")

        if os.path.exists(out_path):
            print(f"⏩ Netzwerk-Flow in '{rel_path}' bereits geprüft. Überspringe...")
            continue

        print(f"🔍 Scanne API-Calls & State in: {rel_path}")
        code = read_folder_code(folder)

        if not code.strip():
            print(f"⚠️ {rel_path} ist leer. Weitergehen.")
            continue

        audit_result = ask_ollama(PROMPT_NETWORK_MAPPING, code)

        if audit_result.startswith("❌ API Fehler"):
            print(f"❌ Fehler bei {rel_path}. Wird protokolliert, damit du es prüfen kannst.")

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# Network Police Report: {rel_path}\n\n" + audit_result)

        time.sleep(1)

    print(f"\n✅ Scan beendet! Alle API-Berichte liegen in {DOKU_DIR} bereit.")
