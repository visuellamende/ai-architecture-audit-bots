"""Frontend Digger – Flutter Deep Architecture Auditor.

Führt eine tiefgehende Architektur-Analyse des Flutter-Frontends durch:
Fat Widgets, State-Management-Qualität, Ladezustände (UX) und
Optimistic UI Patterns. Ergebnisse als Markdown für NotebookLM aufbereitet.
"""

import os
import json
import time
import urllib.request
from dotenv import load_dotenv

load_dotenv()

# --- KONFIGURATION (via .env) ---
BASE_SOURCE_DIR = os.getenv("FRONTEND_SOURCE_DIR", "")
DOKU_DIR = os.path.join(os.getenv("DOKU_BASE_DIR", "output"), "02_Frontend", "NotebookLM_Audits")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:32b")
OLLAMA_API = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")

IGNORE_DIRS = [".dart_tool", "build", "ios", "android", "web", "macos", "windows", "linux", ".git"]
IGNORE_EXTENSIONS = [".g.dart", ".freezed.dart", ".part.dart"]

os.makedirs(DOKU_DIR, exist_ok=True)

MANIFEST = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Menschliche Kuration statt Datenflut.
UX-FOKUS: Perceived Performance, Optimistic UI Updates, Instant Feedback.
ARCHITEKTUR: Strikte Trennung von UI und Business-Logik, sauberes State-Management.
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
            "temperature": 0.1,
            "top_p": 0.5,
            "num_ctx": 16384
        }
    }

    req = urllib.request.Request(
        OLLAMA_API,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "Fehler in der API-Antwort.")
    except Exception as e:
        return f"❌ API Fehler/Timeout: {str(e)}"


PROMPT_DEEP_AUDIT = f"""
DU BIST EIN ERFAHRENER FLUTTER SENIOR ARCHITEKT. ANTWORTE ZWINGEND AUF DEUTSCH.
{MANIFEST}

AUFGABE:
Analysiere den übergebenen Flutter-Code bis ins kleinste Detail. Nenne konkrete Datei- und Klassennamen.

PRÜFE AUF:
1. Fat Widgets: Gibt es Widgets, die UI zeichnen UND Geschäftslogik/API-Calls ausführen?
2. State Management: Wird der State effizient verwaltet oder gibt es unnötige Rebuilds?
3. Instant Feedback (UX): Werden Ladezustände (Skeleton/Spinner) und Fehler (z.B. Offline) nutzerfreundlich abgefangen?
4. Optimistic UI: Werden Aktionen erst in der UI angezeigt und dann im Hintergrund ans Backend gesendet, um Latenz zu verstecken?

NO-BS-REGEL:
Gehe richtig in die Tiefe. Zitiere problematische Code-Stellen. Wenn alles perfekt ist, schreibe "Keine Architektur-Verstöße gefunden."
"""


if __name__ == "__main__":
    if not BASE_SOURCE_DIR:
        print("❌ FRONTEND_SOURCE_DIR ist nicht in der .env gesetzt. Abbruch.")
        exit(1)

    folders_to_scan = get_leaf_directories()
    print(f"📱 Starte DEEP-DIGGER für {len(folders_to_scan)} Flutter-Ordner...\n")

    for folder in folders_to_scan:
        rel_path = os.path.relpath(folder, BASE_SOURCE_DIR)
        safe_name = rel_path.replace(os.sep, "_").replace(".", "_")
        out_path = os.path.join(DOKU_DIR, f"audit_{safe_name}.md")

        if os.path.exists(out_path):
            print(f"⏩ Ordner '{rel_path}' bereits analysiert. Überspringe...")
            continue

        print(f"🔍 Analysiere tief: {rel_path}")
        code = read_folder_code(folder)

        if not code.strip():
            print(f"⚠️ Ordner {rel_path} enthält keinen lesbaren Dart-Code. Überspringe.")
            continue

        audit_result = ask_ollama(PROMPT_DEEP_AUDIT, code)

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# Deep Audit: {rel_path}\n\n" + audit_result)

        time.sleep(1)

    print(f"\n🎉 Alle {len(folders_to_scan)} Detail-Analysen liegen in {DOKU_DIR} bereit für NotebookLM.")
