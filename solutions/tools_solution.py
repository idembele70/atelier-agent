"""Solution des exercices 2 et 5 (outils). Lance : python solutions/agent_solution.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools import REGISTRY as BASE_REGISTRY, SCHEMAS as BASE_SCHEMAS, get_failed_tests  # noqa: E402


# ---------- Exercice 2 : comparer deux runs
def compare_runs(run_a: str, run_b: str) -> dict:
    fails_a = {t["name"] for t in get_failed_tests(run_a)}
    fails_b = {t["name"] for t in get_failed_tests(run_b)}
    return {
        "nouveaux_echecs": sorted(fails_b - fails_a),   # régressions : le plus important !
        "corriges": sorted(fails_a - fails_b),
        "echecs_persistants": sorted(fails_a & fails_b),
    }


# ---------- Exercice 5 : action "sensible" -> on simule la création d'un ticket
TICKETS_FILE = Path(__file__).parent / "tickets.json"


def create_ticket(title: str, description: str) -> dict:
    tickets = json.loads(TICKETS_FILE.read_text()) if TICKETS_FILE.exists() else []
    ticket = {"id": f"BUG-{len(tickets) + 1}", "title": title, "description": description}
    tickets.append(ticket)
    TICKETS_FILE.write_text(json.dumps(tickets, indent=2, ensure_ascii=False))
    return ticket


REGISTRY = {**BASE_REGISTRY, "compare_runs": compare_runs, "create_ticket": create_ticket}

# Outils qui modifient le monde réel -> confirmation humaine obligatoire
NEEDS_APPROVAL = {"create_ticket"}

SCHEMAS = BASE_SCHEMAS + [
    {
        "type": "function",
        "function": {
            "name": "compare_runs",
            "description": "Compare deux runs : nouveaux échecs (régressions), échecs corrigés, échecs persistants.",
            "parameters": {
                "type": "object",
                "properties": {
                    "run_a": {"type": "string", "description": "Run de référence (le plus ancien)"},
                    "run_b": {"type": "string", "description": "Run à comparer (le plus récent)"},
                },
                "required": ["run_a", "run_b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "Crée un ticket de bug. À utiliser uniquement pour une régression confirmée.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["title", "description"],
            },
        },
    },
]
