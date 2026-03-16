"""Zentrale Manifest-Texte für alle Audit-Bots.

Dieses Modul enthält die projektbezogenen Kontext-Strings (Manifeste),
die jedem LLM-Prompt als Projektbeschreibung vorangestellt werden.
Hier können Manifeste angepasst werden, ohne die Bot-Skripte zu ändern.
"""

MANIFEST_FRONTEND = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Herausragende UX und höchste Standards bei der UI-Entwicklung.
ARCHITEKTUR-ZIEL: Absolute Wartbarkeit (DRY - Don't Repeat Yourself). Eine Single Source of Truth für das gesamte Design.
"""

MANIFEST_BACKEND = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Menschliche Kuration statt Datenflut.
UX-FOKUS: Keine Wartezeiten, flüssiges Arbeiten ('snappy'), Instant Feedback.
ARCHITEKTUR: Clean Architecture, höchste Wartbarkeit.
"""

MANIFEST_BUSINESS = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Menschliche Kuration statt automatisierter Datenflut. Nutzer sollen sich auf das Wesentliche konzentrieren können.
ARCHITEKTUR-ZIEL: Leichte Wartbarkeit und höchste Standards durch strikte Trennung von Technik und Fachlichkeit.
"""

MANIFEST_NETWORK = """
PROJEKT: NoteLog - Das Zuhause für Projekt-Kontext.
ZIEL: Herausragende UX durch absolute Minimierung von Ladezeiten ("Snappy").
ARCHITEKTUR-ZIEL: Single Source of Truth im Frontend. Daten werden EINMAL geladen, im State (Cache) gehalten und von allen UI-Komponenten geteilt.
"""
