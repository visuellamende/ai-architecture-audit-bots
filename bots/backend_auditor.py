"""Backend Tech Auditor – Clean Architecture & Performance Scanner.

Analysiert Python-Backend-Module auf zwei Dimensionen:
1. Clean Architecture: Schichtentrennung, God Objects, hartcodierte Konfiguration.
2. Performance: N+1 Queries, Blocking I/O in Async, unnötige Serialisierung.
Ergebnisse werden als Markdown-Berichte im konfigurierten Ausgabeordner gespeichert.
"""

import os
import json
import time
import urllib.request
from dotenv import load_dotenv

load_dotenv()

# --- KONFIGURATION (via .env) ---
BASE_SOURCE_DIR = os.getenv("BACKEND_SOURCE_DIR", "")
_DOKU_BASE = os.path.join(os.getenv("DOKU_BASE_DIR", "output"), "01_Backend")
DOKU_ARCH_DIR = os.path.join(_DOKU_BASE, "clean_architecture")
DOKU_SPEED_DIR = os.path.join(_DOKU_BASE, "performance")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:32b")
OLLAMA_API = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")

IGNORE_DIRS = ["__pycache__", "vendor", "mock", ".git", ".venv", "tests", "migrations"]

os.makedirs(DOKU_ARCH_DIR, exist_ok=True)
os.makedirs(DOKU_SPEED_DIR, exist_ok=True)

MANIFEST = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Menschliche Kuration statt Datenflut.
UX-FOKUS: Keine Wartezeiten, flüssiges Arbeiten ('snappy'), Instant Feedback.
ARCHITEKTUR: Clean Architecture, höchste Wartbarkeit.
"""


def get_modules_to_scan():
    """Gibt alle scanfähigen Top-Level-Module im Backend-Verzeichnis zurück.

    Returns:
        list[str]: Sortierte Liste von Modulnamen (Ordnernamen).
    """
    if not os.path.exists(BASE_SOURCE_DIR):
        print(f"❌ Fehler: Basis-Ordner nicht gefunden: {BASE_SOURCE_DIR}")
        return []
    return sorted([
        d for d in os.listdir(BASE_SOURCE_DIR)
        if os.path.isdir(os.path.join(BASE_SOURCE_DIR, d))
        and d not in IGNORE_DIRS and not d.startswith(".")
    ])


def read_module_code(module_name):
    """Liest und konkateniert alle .py-Dateien eines Moduls rekursiv.

    Args:
        module_name (str): Name des zu lesenden Moduls (Unterordner in BASE_SOURCE_DIR).

    Returns:
        str: Zusammengeführter Quellcode aller Python-Dateien.
    """
    source_dir = os.path.join(BASE_SOURCE_DIR, module_name)
    combined_code = ""
    for root, dirs, files in os.walk(source_dir):
        if any(x in root for x in IGNORE_DIRS):
            continue
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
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


PROMPT_CLEAN_ARCH = f"""
DU BIST EIN GNADENLOSER SENIOR BACKEND ARCHITEKT.
ANTWORTE AUSSCHLIESSLICH UND ZWINGEND AUF DEUTSCH.

{MANIFEST}

AUFGABE:
Analysiere den Code auf Verletzungen der Clean Architecture und Wartbarkeits-Blocker.

PRÜFE AUF DIESE 3 VERSTÖSSE:
1. Schichten-Leakage (Separation of Concerns): Greifen API-Router/Controller direkt auf die Datenbank zu, anstatt über einen Service-Layer zu gehen? Befinden sich SQL-Queries in den HTTP-Routen?
2. God Objects & Fat Services: Gibt es Klassen oder Funktionen, die zu viele Verantwortlichkeiten bündeln (Verstoß gegen Single Responsibility)?
3. Hardcoded Configs: Findest du hartcodierte URLs, Credentials oder Magic Numbers, die in Umgebungsvariablen (.env) gehören?

NO-BS-REGEL:
Zitiere die fehlerhaften Code-Zeilen. Sei extrem streng. Wenn die Schichten perfekt getrennt sind, schreibe: "✅ Clean Architecture: Keine Schichten-Verletzungen gefunden."
"""

PROMPT_SPEED = f"""
DU BIST EIN EXTREM KRITISCHER PERFORMANCE-AUDITOR FÜR PYTHON-BACKENDS.
ANTWORTE AUSSCHLIESSLICH UND ZWINGEND AUF DEUTSCH.

{MANIFEST}

AUFGABE:
Analysiere den Code auf unsichtbare Performance-Bremsen und Skalierungs-Risiken.

PRÜFE AUF DIESE 3 VERSTÖSSE:
1. N+1 Queries & ORM-Fallen: Gibt es Schleifen (for/while), in denen Datenbankabfragen stattfinden? Fehlen `joinedload` oder ähnliche Eager-Loading-Strategien bei relationalen Daten?
2. Blocking I/O in Async: Werden in asynchronen Funktionen (`async def`) synchrone, blockierende Befehle aufgerufen (z.B. `time.sleep()`, synchrone `requests`, langwierige CPU-Berechnungen ohne Hintergrund-Task)?
3. Unnötige Serialisierung: Werden gigantische Datensätze aus der DB geladen, obwohl nur zwei Felder an die API zurückgegeben werden?

NO-BS-REGEL:
Nenne exakt die Methode und die Zeile, die unter Last zusammenbrechen wird. Erkläre in einem Satz das Risiko. Wenn der Code absolut hochperformant ist, schreibe: "🚀 Performance sauber: Keine Engpässe gefunden."
"""


if __name__ == "__main__":
    if not BASE_SOURCE_DIR:
        print("❌ BACKEND_SOURCE_DIR ist nicht in der .env gesetzt. Abbruch.")
        exit(1)

    modules = get_modules_to_scan()
    print(f"🚀 Starte extremen Tech-Audit für {len(modules)} Module...")

    for module in modules:
        arch_file = os.path.join(DOKU_ARCH_DIR, f"clean_arch_{module}.md")
        speed_file = os.path.join(DOKU_SPEED_DIR, f"speed_{module}.md")

        if os.path.exists(arch_file) and os.path.exists(speed_file):
            print(f"⏩ Modul {module.upper()} bereits auditiert. Überspringe...")
            continue

        print(f"\n📂 Analysiere technische Architektur von: {module.upper()}")
        code = read_module_code(module)

        if not code.strip():
            print(f"⚠️ {module} leer. Überspringe.")
            continue

        if not os.path.exists(arch_file):
            print("⏳ Prüfe Schichtentrennung (Clean Architecture)...")
            res = ask_ollama(PROMPT_CLEAN_ARCH, code)
            if res.startswith("❌ API Fehler"):
                print(f"❌ Fehler bei {module}. Wird protokolliert.")
            with open(arch_file, "w", encoding="utf-8") as f:
                f.write(f"# Clean Architecture Audit: {module.capitalize()}\n\n" + res)

        if not os.path.exists(speed_file):
            print("⏳ Suche nach N+1 Queries und Latenz-Risiken...")
            res = ask_ollama(PROMPT_SPEED, code)
            with open(speed_file, "w", encoding="utf-8") as f:
                f.write(f"# Speed Audit: {module.capitalize()}\n\n" + res)

        print(f"✅ {module} fertig.")
        time.sleep(1)

    print("\n🎉 Alle Tech-Scans abgeschlossen! Das Backend ist geröngt.")
