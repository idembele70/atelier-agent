"""
Le "CERVEAU" de l'agent. Deux implémentations interchangeables :

- MockLLM   : un faux LLM à règles fixes. Pas d'IA, mais il "parle" exactement
              comme un vrai (il renvoie des tool_calls). Sert à comprendre la boucle
              sans installer quoi que ce soit.
- OllamaLLM : un vrai petit modèle open source qui tourne sur ton PC via Ollama.

Les deux ont la même méthode : chat(messages, tools) -> message de l'assistant (dict).
"""
import json
import urllib.request


class MockLLM:
    """Simule un LLM qui décide quoi faire en regardant l'historique des messages."""

    def chat(self, messages: list[dict], tools: list[dict]) -> dict:
        question = next(m["content"] for m in messages if m["role"] == "user").lower()
        available = {t["function"]["name"] for t in tools}
        done = [m for m in messages if m["role"] == "tool"]
        called = [m.get("tool_name") for m in done]

        # Étape 1 : je ne connais pas les runs -> je demande la liste
        if "list_runs" not in called:
            return self._call("list_runs", {})

        runs = json.loads(next(m["content"] for m in done if m["tool_name"] == "list_runs"))
        last = runs[-1]

        # Scénario "comparaison" (utilisable après l'exercice 2)
        if "compar" in question and "compare_runs" in available and len(runs) >= 2:
            if "compare_runs" not in called:
                return self._call("compare_runs", {"run_a": runs[-2], "run_b": last})
            diff = json.loads(done[-1]["content"])
            return self._answer(f"Comparaison {runs[-2]} -> {last} : {json.dumps(diff, ensure_ascii=False)}")

        # Étape 2 : résumé du dernier run
        if "get_run_summary" not in called:
            return self._call("get_run_summary", {"run": last})

        summary = json.loads(next(m["content"] for m in done if m["tool_name"] == "get_run_summary"))

        # Étape 3 : s'il y a des échecs, je vais chercher le détail
        if summary["FAIL"] > 0 and "get_failed_tests" not in called:
            return self._call("get_failed_tests", {"run": last})

        # Étape 4 : j'ai assez d'infos -> réponse finale (pas de tool_calls = fin de boucle)
        lines = [f"Dernier run : {last} ({summary['pipeline']}) -> "
                 f"{summary['PASS']} PASS, {summary['FAIL']} FAIL, {summary['SKIP']} SKIP."]
        if "get_failed_tests" in called:
            for t in json.loads(next(m["content"] for m in done if m["tool_name"] == "get_failed_tests")):
                lines.append(f"- [{t['suite']}] {t['name']} : {t['message']}")
        return self._answer("\n".join(lines))

    @staticmethod
    def _call(name, args):
        return {"role": "assistant", "content": "",
                "tool_calls": [{"function": {"name": name, "arguments": args}}]}

    @staticmethod
    def _answer(text):
        return {"role": "assistant", "content": text}


class OllamaLLM:
    """Appelle un modèle local via l'API REST d'Ollama (POST /api/chat)."""

    def __init__(self, model: str = "qwen3:1.7b", url: str = "http://localhost:11434/api/chat", think: bool = False):
        self.model = model
        self.url = url
        self.think = think  # False = pas de raisonnement affiché -> beaucoup plus rapide sur CPU

    def chat(self, messages: list[dict], tools: list[dict]) -> dict:
        payload = {"model": self.model, "messages": messages, "tools": tools, "stream": False,
                   "think": self.think}
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read())["message"]
