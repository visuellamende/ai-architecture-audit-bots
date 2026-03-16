"""UI Police Bot – Flutter Design System Enforcer.

Scannt alle Flutter-Ordner auf Verstöße gegen das Design System:
hardcodierte Farben, Magic Numbers im Spacing und Inline-Typography.
Ergebnisse werden als Markdown-Berichte im konfigurierten Ausgabeordner gespeichert.
"""

import os
import json
import time
import urllib.request
from dotenv import load_dotenv

load_dotenv()

# --- KONFIGURATION (via .env) ---
BASE_SOURCE_DIR = os.getenv("FRONTEND_SOURCE_DIR", "")
DOKU_DIR = os.path.join(os.getenv("DOKU_BASE_DIR", "output"), "02_Frontend", "Design_Police")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:32b")
OLLAMA_API = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")

IGNORE_DIRS = [".dart_tool", "build", "ios", "android", "web", "macos", "windows", "linux", ".git"]
IGNORE_EXTENSIONS = [".g.dart", ".freezed.dart", ".part.dart"]

os.makedirs(DOKU_DIR, exist_ok=True)

MANIFEST = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Herausragende UX und höchste Standards bei der UI-Entwicklung.
ARCHITEKTUR-ZIEL: Absolute Wartbarkeit (DRY - Don't Repeat Yourself). Eine Single Source of Truth für das gesamte Design.
"""


def get_leaf_directories():
    """Gibt alle Flutter-Ordner zurück, die tatsächlichen Dart-Code enthalten.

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
        with urllib.request.urlopen(req, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "Fehler in der API-Antwort.")
    except Exception as e:
        return f"❌ API Fehler/Timeout: {str(e)}"


PROMPT_UI_POLICE = f"""
DU BIST EIN GNADENLOSER FLUTTER DESIGN SYSTEM ENFORCER UND UI-POLIZIST.
ANTWORTE ZWINGEND AUF DEUTSCH.

{MANIFEST}

AUFGABE:
Durchsuche den Flutter-Code nach architektonischen Design-Sünden. Dein Ziel ist es, Spaghetticode im UI-Layer zu vernichten.

PRÜFE AUF DIESE 3 VERSTÖSSE:
1. Hardcoded Colors: Finde jede Instanz von `Color(0xFF...)` oder `Colors.red`, `Colors.grey[200]`. Farben MÜSSEN aus `Theme.of(context).colorScheme` oder zentralen Design-Tokens kommen.
2. Magic Numbers (Spacing/Sizing): Finde hardcodierte Werte in `EdgeInsets.all(16)` oder `SizedBox(height: 24)`. Solche Werte gehören in eine zentrale Konstanten-Datei (z.B. `AppSpacing.md`).
3. Inline Typography: Finde hartcodierte `TextStyle(fontSize: 14, fontWeight: FontWeight.bold)`. Text-Styles MÜSSEN über `Theme.of(context).textTheme` referenziert werden.

NO-BS-REGEL:
Zitiere den fehlerhaften Code und nenne die Datei. Sei pingelig!
Wenn der Code absolut sauber ist und das Theme perfekt nutzt, schreibe ausschließlich: "🚨 Vorbildlich: Keine Design-System-Verstöße gefunden."
"""


if __name__ == "__main__":
    if not BASE_SOURCE_DIR:
        print("❌ FRONTEND_SOURCE_DIR ist nicht in der .env gesetzt. Abbruch.")
        exit(1)

    folders = get_leaf_directories()
    print(f"🚓 Starte UI-Polizei-Patrouille für {len(folders)} Flutter-Ordner...\n")

    for folder in folders:
        rel_path = os.path.relpath(folder, BASE_SOURCE_DIR)
        safe_name = rel_path.replace(os.sep, "_").replace(".", "_")
        out_path = os.path.join(DOKU_DIR, f"ui_police_{safe_name}.md")

        if os.path.exists(out_path):
            print(f"⏩ Revier '{rel_path}' bereits kontrolliert. Überspringe...")
            continue

        print(f"🔍 Razzia in: {rel_path}")
        code = read_folder_code(folder)

        if not code.strip():
            print(f"⚠️ {rel_path} ist leer. Weitergehen.")
            continue

        audit_result = ask_ollama(PROMPT_UI_POLICE, code)

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# UI-Polizei Report: {rel_path}\n\n" + audit_result)

        time.sleep(1)

    print(f"\n🚔 Patrouille beendet! Alle Berichte liegen in {DOKU_DIR} bereit.")
