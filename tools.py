"""
Les OUTILS de l'agent.

Un outil = une fonction Python normale + une "fiche descriptive" (schéma JSON)
que le LLM lit pour savoir QUAND et COMMENT l'appeler.
Le LLM n'exécute jamais rien lui-même : il DEMANDE un appel, c'est ton code qui l'exécute.
"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


def _load(run: str) -> dict:
    path = DATA_DIR / f"{run}.json"
    if not path.exists():
        raise FileNotFoundError(f"Run inconnu : {run}. Utilise list_runs pour voir les runs disponibles.")
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- outils

def list_runs() -> list[str]:
    """Liste les exécutions de tests disponibles (de la plus ancienne à la plus récente)."""
    return sorted(p.stem for p in DATA_DIR.glob("run_*.json"))


def get_run_summary(run: str) -> dict:
    """Compte les PASS / FAIL / SKIP d'un run."""
    data = _load(run)
    summary = {"run": run, "pipeline": data["pipeline"], "PASS": 0, "FAIL": 0, "SKIP": 0}
    for t in data["tests"]:
        summary[t["status"]] += 1
    return summary


def get_failed_tests(run: str) -> list[dict]:
    """Retourne le détail des tests en échec d'un run."""
    data = _load(run)
    return [
        {"name": t["name"], "suite": t["suite"], "message": t["message"]}
        for t in data["tests"] if t["status"] == "FAIL"
    ]

# TODO Exercice 2 : écris compare_runs(run_a, run_b) ici
# Elle doit retourner : nouveaux échecs, échecs corrigés, échecs persistants.
def compare_runs(run_a, run_b):
    fails_run_a = {tuple(test.items()) for test in get_failed_tests(run_a)}
    fails_run_b = {tuple(test.items()) for test in get_failed_tests(run_b)}
    new_failure = (fails_run_b - fails_run_a)
    new_failure = [dict(t) for t in new_failure]
    persistant_failure = (fails_run_a & fails_run_b)
    persistant_failure = [dict(t) for t in persistant_failure]
    fixed_failure = (fails_run_a - fails_run_b)
    fixed_failure = [dict(t) for t in fixed_failure]
    return { "nouveaux échecs": new_failure, "corriges": fixed_failure, "echecs_persistants": persistant_failure}

# ---------------------------------------------------------------- registre

# Fonction Python appelée quand le LLM demande l'outil "nom"
REGISTRY = {
    "list_runs": list_runs,
    "get_run_summary": get_run_summary,
    "get_failed_tests": get_failed_tests,
    "compare_runs": compare_runs

}

# Fiches descriptives envoyées au LLM (format "function calling", compatible Ollama / OpenAI)
SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_runs",
            "description": "Liste les exécutions de tests (runs) disponibles, triées de la plus ancienne à la plus récente.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_run_summary",
            "description": "Donne le nombre de tests PASS, FAIL et SKIP d'un run.",
            "parameters": {
                "type": "object",
                "properties": {"run": {"type": "string", "description": "Nom du run, ex: run_2026-11-27"}},
                "required": ["run"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_failed_tests",
            "description": "Donne le nom, la suite et le message d'erreur de chaque test en échec d'un run.",
            "parameters": {
                "type": "object",
                "properties": {"run": {"type": "string", "description": "Nom du run, ex: run_2026-11-27"}},
                "required": ["run"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_runs",
            "description": "compare deux exécutions",
            "parameters": {
                "type": "object",
                "properties": {
                    "run_a": {"type": "string", "description": "Nom du premier run, ex: run_2026-11-27"},
                    "run_b": {"type": "string", "description": "Nom du deuxième run, ex: run_2026-11-26"}
                    },
                "required": ["run_a", "run_b"],
            },
        },
    },
]
