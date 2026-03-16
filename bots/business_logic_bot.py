"""Business Logic Bot – Fachlogik-Extraktor für Python-Backend-Module.

Analysiert Backend-Module und extrahiert die reine Fachlogik (Business Logic)
als strukturierte Domain-Blueprints im Markdown-Format – verständlich für
Product Owner, nicht nur für Entwickler.
"""

import os
import json
import time
import urllib.request
from dotenv import load_dotenv

load_dotenv()

# --- KONFIGURATION (via .env) ---
BASE_SOURCE_DIR = os.getenv("BACKEND_SOURCE_DIR", "")
DOKU_BUSINESS_DIR = os.path.join(os.getenv("DOKU_BASE_DIR", "output"), "03_Business_Logic")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:32b")
OLLAMA_API = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")

IGNORE_DIRS = ["__pycache__", "vendor", "mock", ".git", ".venv", "tests", "migrations"]

os.makedirs(DOKU_BUSINESS_DIR, exist_ok=True)

MANIFEST = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Menschliche Kuration statt automatisierter Datenflut. Nutzer sollen sich auf das Wesentliche konzentrieren können.
ARCHITEKTUR-ZIEL: Leichte Wartbarkeit und höchste Standards durch strikte Trennung von Technik und Fachlichkeit.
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
        with urllib.request.urlopen(req, timeout=900) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "Fehler in der API-Antwort.")
    except Exception as e:
        return f"❌ API Fehler/Timeout: {str(e)}"


PROMPT_BUSINESS_LOGIC = f"""
DU BIST EIN DEUTSCHSPRACHIGER DOMAIN EXPERT UND SOFTWARE ARCHITEKT.
ANTWORTE AUSSCHLIESSLICH UND ZWINGEND AUF DEUTSCH.

{MANIFEST}

AUFGABE:
Analysiere den Code und extrahiere AUSSCHLIESSLICH die reine Fachlogik (Business Logic).
Ignoriere technisches Boilerplate (FastAPI-Router, SQL-Alchemy-Setup, JSON-Serialisierung).

Erstelle ein Markdown-Dokument mit exakt dieser Struktur:

## 1. Der Fachliche Zweck (The "Why")
Ein kurzer, prägnanter Absatz: Welches reale Problem löst dieses Modul für den Nutzer? Wie unterstützt es das Ziel der "menschlichen Kuration"?

## 2. Die Kern-Entitäten (The "What")
Liste die wichtigsten fachlichen Objekte auf (z.B. User, Space, Invoice) und beschreibe sie in einem Satz.
VERBOTEN: Nenne KEINE technischen Klassen wie Services, DAOs, Controller, Repositories oder Datenbank-Modelle!

## 3. Die Use Cases & Geschäftsregeln (The "How")
Welche Aktionen können ausgeführt werden? Unterteile nach Aktionen und nenne die harten Regeln in Bulletpoints.
Beispiel:
* **Aktion:** Eintrag erstellen
  * **Regel:** Ein Eintrag muss zwingend einem Space zugeordnet sein.
  * **Regel:** Nur Mitglieder des Spaces dürfen Einträge erstellen.

## 4. Invarianten (Die eisernen Gesetze)
Was darf in diesem Modul unter gar keinen Umständen passieren? Nenne die absoluten roten Linien der Fachlichkeit.

TONFALL:
Sei extrem präzise. Schreibe für einen Product Owner, nicht für einen Compiler.
"""


if __name__ == "__main__":
    if not BASE_SOURCE_DIR:
        print("❌ BACKEND_SOURCE_DIR ist nicht in der .env gesetzt. Abbruch.")
        exit(1)

    modules = get_modules_to_scan()
    print(f"👔 Starte Business-Logic-Extraktion für {len(modules)} Module...")

    for module in modules:
        doc_file = os.path.join(DOKU_BUSINESS_DIR, f"business_{module}.md")

        if os.path.exists(doc_file):
            print(f"⏩ Business-Doku für {module.upper()} existiert bereits. Überspringe...")
            continue

        print(f"\n🧠 Extrahiere Fachlogik aus Modul: {module.upper()}")
        code = read_module_code(module)

        if not code.strip():
            print(f"⚠️ {module} leer. Überspringe.")
            continue

        print("⏳ Generiere Domain Blueprint...")
        res = ask_ollama(PROMPT_BUSINESS_LOGIC, code)

        with open(doc_file, "w", encoding="utf-8") as f:
            f.write(f"# Domain Blueprint: {module.capitalize()}\n\n" + res)

        print(f"✅ Blueprint für {module} gespeichert.")
        time.sleep(1)

    print("\n🎉 Alle Business-Blueprints erfolgreich erstellt!")
