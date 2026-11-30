"""
La BOUCLE AGENTIQUE — le cœur de tout ce qu'on appelle "agent".

    tant que pas fini :
        1. le LLM lit l'historique et DÉCIDE  (réponse finale OU appel d'outil)
        2. si appel d'outil -> ton code l'EXÉCUTE
        3. le résultat est AJOUTÉ à l'historique -> retour en 1

Usage :
    python agent.py                                  # faux LLM, aucune install
    python agent.py --ollama                         # vrai modèle local (qwen3:1.7b)
    python agent.py --ollama --model qwen3:4b "Quels tests ont échoué ?"
"""
import argparse
import json

from llm import MockLLM, OllamaLLM
from tools import REGISTRY, SCHEMAS

SYSTEM_PROMPT = (
    "Tu es un assistant QA. Tu analyses des résultats de tests automatisés "
    "(Robot Framework / Playwright). Utilise les outils pour obtenir les données : "
    "n'invente jamais un résultat. Réponds en français, de façon concise."
)

MAX_STEPS = 8  # garde-fou : un agent sans limite peut boucler à l'infini

# TODO Exercice 3 : gérer un outil inconnu et une erreur d'exécution
def execute_tool(name: str, args) -> str:
    if name not in REGISTRY:
        return json.dumps({"error": f"Outil inconnu '{name}'. Outils disponibles {list(REGISTRY)}"})
    try:
        if isinstance(args, str):
            args = json.loads(args or "{}")
    except json.JSONDecodeError:
        return json.dumps({"error": f"Arguments JSON invalides : {args}"})

    try:
        return json.dumps(REGISTRY[name](**args), ensure_ascii=False)
    except TypeError as e:
        return json.dumps({"error": f"Arguments incorrects pour {name} : {e}"})
    except Exception as e:
        return json.dumps({"error": str(e)})

def run_agent(question: str, llm) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for step in range(1, MAX_STEPS + 1):
        print(f"\n--- Étape {step} ---")

        # 1. DÉCIDER
        msg = llm.chat(messages, SCHEMAS)
        messages.append(msg)
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls:                      # pas d'outil demandé = réponse finale
            # print(json.dumps(messages, indent=2, ensure_ascii=False))
            print("🧠 Réponse finale")
            return msg.get("content", "")

        for call in tool_calls:
            name = call["function"]["name"]
            args = call["function"].get("arguments", {})
            print(f"🔧 Action      : {name}({args})")

            # 2. AGIR
            # TODO Exercice 3 : gérer un outil inconnu et une erreur d'exécution
            # result = REGISTRY[name](**args)

            # 3. OBSERVER
            # content = json.dumps(result, ensure_ascii=False)
            content = execute_tool(name, args)
            # print(f"👀 Observation : {content[:150]}{'...' if len(content) > 150 else ''}")
            print(f"👀 Observation : {content[:150]}")
            messages.append({"role": "tool", "tool_name": name, "content": content})

    return f"⛔ Arrêt : limite de {MAX_STEPS} étapes atteinte sans réponse finale."

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("question", nargs="?", default="Fais-moi le bilan du dernier run de tests.")
    p.add_argument("--ollama", action="store_true", help="utiliser un vrai modèle via Ollama")
    p.add_argument("--model", default="qwen3:1.7b")
    p.add_argument("--think", action="store_true", help="activer le raisonnement (plus lent)")
    a = p.parse_args()

    llm = OllamaLLM(a.model, think=a.think) if a.ollama else MockLLM()
    print(f"❓ Question : {a.question}")
    print("\n✅ " + run_agent(a.question, llm))
