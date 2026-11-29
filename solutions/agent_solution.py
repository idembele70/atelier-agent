"""
Solution des exercices 3 et 5 (boucle robuste + humain dans la boucle).

    python solutions/agent_solution.py "Compare les deux derniers runs"
    python solutions/agent_solution.py --ollama "Compare les deux derniers runs et crée un ticket pour chaque régression"
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from llm import MockLLM, OllamaLLM  # noqa: E402
from tools_solution import NEEDS_APPROVAL, REGISTRY, SCHEMAS  # noqa: E402
from agent import SYSTEM_PROMPT, MAX_STEPS  # noqa: E402


def execute_tool(name: str, args) -> str:
    """Exercice 3 : ne jamais faire planter la boucle -> renvoyer l'erreur au LLM pour qu'il se corrige."""
    if name not in REGISTRY:
        return json.dumps({"error": f"Outil inconnu '{name}'. Outils disponibles : {list(REGISTRY)}"})
    try:
        if isinstance(args, str):
            args = json.loads(args or "{}")
    except json.JSONDecodeError:
        return json.dumps({"error": f"Arguments JSON invalides : {args}"})

    # Exercice 5 : humain dans la boucle pour les actions sensibles
    if name in NEEDS_APPROVAL:
        answer = input(f"⚠️  L'agent veut exécuter {name}({args}). Autoriser ? [o/N] ").strip().lower()
        if answer != "o":
            return json.dumps({"error": "Action refusée par l'utilisateur. Ne réessaie pas."})

    try:
        return json.dumps(REGISTRY[name](**args), ensure_ascii=False)
    except TypeError as e:           # mauvais nom/nombre d'arguments
        return json.dumps({"error": f"Arguments incorrects pour {name} : {e}"})
    except Exception as e:           # erreur métier (ex: run inconnu)
        return json.dumps({"error": str(e)})


def run_agent(question: str, llm) -> str:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        print(f"\n--- Étape {step} ---")
        msg = llm.chat(messages, SCHEMAS)
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            return msg.get("content", "")
        for call in calls:
            name, args = call["function"]["name"], call["function"].get("arguments", {})
            print(f"🔧 Action      : {name}({args})")
            content = execute_tool(name, args)
            print(f"👀 Observation : {content[:150]}")
            messages.append({"role": "tool", "tool_name": name, "content": content})
    return f"⛔ Limite de {MAX_STEPS} étapes atteinte."


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("question", nargs="?", default="Compare les deux derniers runs.")
    p.add_argument("--ollama", action="store_true")
    p.add_argument("--model", default="qwen3:1.7b")
    p.add_argument("--think", action="store_true", help="activer le raisonnement (plus lent)")
    a = p.parse_args()
    llm = OllamaLLM(a.model, think=a.think) if a.ollama else MockLLM()
    print(f"❓ Question : {a.question}")
    print("\n✅ " + run_agent(a.question, llm))
