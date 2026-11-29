# 🤖 Atelier débutant — Construire ton premier agent IA (sans framework)

**Objectif :** comprendre ce qu'est un workflow agentique en le codant toi-même, en ~150 lignes de Python, sans LangChain ni autre framework. Une fois que tu as compris la boucle, tous les frameworks (LangGraph, CrewAI, smolagents, OpenCode, Claude Code…) deviennent lisibles : ils emballent tous la même mécanique.

**Fil rouge QA :** un agent qui analyse des résultats de tests (style Robot Framework / Playwright) et répond à des questions comme « fais-moi le bilan du dernier run » ou « quelles régressions depuis hier ? ».

**Prérequis :** Python 3.10+. Aucune dépendance pour les exercices 1 à 3. Ollama pour l'exercice 4.

---

## 0. La théorie en 2 minutes

### LLM « classique » vs agent

| | Chatbot classique | Agent |
|---|---|---|
| Interaction | 1 question → 1 réponse | Boucle de plusieurs étapes |
| Accès au monde | Aucun (que ses connaissances) | Via des **outils** (fonctions, API, fichiers…) |
| Qui décide de la suite ? | Toi | **Le LLM** choisit l'action suivante |

### Les 4 briques d'un agent

1. **Le modèle (cerveau)** — décide quoi faire → `llm.py`
2. **Les outils (mains)** — des fonctions normales + une fiche descriptive JSON → `tools.py`
3. **La boucle (moteur)** — décider → agir → observer → recommencer → `agent.py`
4. **La mémoire (contexte)** — ici, simplement la liste `messages` qui grandit à chaque étape

### Le point clé à retenir

> **Le LLM n'exécute jamais rien.** Il renvoie un message du type
> `{"tool_calls": [{"function": {"name": "get_failed_tests", "arguments": {"run": "run_2026-11-27"}}}]}`.
> C'est **ton code** qui exécute la fonction, puis renvoie le résultat au LLM dans un message `role: "tool"`.
> Quand le LLM répond **sans** `tool_calls`, la boucle s'arrête : c'est la réponse finale.

C'est le pattern **ReAct** (*Reason + Act*) : Pensée → Action → Observation → … → Réponse.

```
 ┌──────────────┐   messages + schémas outils   ┌──────────┐
 │  agent.py    │ ─────────────────────────────▶ │   LLM    │
 │  (la boucle) │ ◀───────────────────────────── │          │
 └──────┬───────┘   tool_calls OU réponse finale └──────────┘
        │ exécute
        ▼
 ┌──────────────┐
 │  tools.py    │  → résultat ajouté à messages (role: "tool")
 └──────────────┘
```

---

## Structure du projet

```
atelier-agent/
├── agent.py        ← la boucle (à compléter : exercice 3)
├── tools.py        ← les outils (à compléter : exercice 2)
├── llm.py          ← MockLLM (faux cerveau) + OllamaLLM (vrai modèle local)
├── data/           ← 2 runs de tests simulés (JSON)
└── solutions/      ← corrigés — à ouvrir APRÈS avoir essayé 😉
```

---

## Exercice 1 — Observer la boucle (10 min)

```bash
python agent.py
```

Tu vois défiler les étapes `🔧 Action` / `👀 Observation` puis `🧠 Réponse finale`.

Le `MockLLM` n'est **pas** une IA : ce sont des `if` qui imitent ce que ferait un vrai modèle. Ça permet de comprendre la mécanique sans aucune installation.

**Questions à te poser (réponds par écrit, c'est le meilleur moyen de retenir) :**
1. Combien d'appels au « LLM » ont eu lieu ? Combien d'appels d'outils ?
2. Pourquoi l'agent appelle-t-il `list_runs` en premier ?
3. Dans `agent.py`, quelle ligne fait sortir de la boucle ?
4. Ajoute `print(json.dumps(messages, indent=2, ensure_ascii=False))` juste avant le `return` final : regarde l'historique complet. C'est **ça**, le contexte que le LLM relit à chaque étape.
5. Passe `MAX_STEPS` à `2` et relance. Que se passe-t-il ? Pourquoi ce garde-fou est indispensable ?

---

## Exercice 2 — Créer ton premier outil (20 min)

Dans `tools.py`, écris `compare_runs(run_a, run_b)` qui retourne :

```python
{"nouveaux_echecs": [...], "corriges": [...], "echecs_persistants": [...]}
```

Puis :
1. Ajoute-la au dictionnaire `REGISTRY`.
2. Ajoute sa fiche dans `SCHEMAS` (copie un schéma existant et adapte). **Soigne la `description`** : c'est la seule chose que le LLM lit pour savoir quand utiliser l'outil.
3. Lance : `python agent.py "Compare les deux derniers runs"`

Le `MockLLM` détecte automatiquement `compare_runs` s'il existe. Résultat attendu : `Login Mot De Passe Invalide` en nouvel échec, `Export CSV Previsions` en échec persistant.

💡 *Astuce : `get_failed_tests` existe déjà, et les opérations sur les `set` Python (`-`, `&`) font tout le travail.*

---

## Exercice 3 — Rendre la boucle robuste (20 min)

Aujourd'hui, `REGISTRY[name](**args)` fait **planter** tout l'agent si :
- le LLM invente un outil qui n'existe pas (ça arrive souvent avec les petits modèles) ;
- il passe de mauvais arguments ;
- l'outil lève une erreur (ex : run inconnu).

**À faire :** crée une fonction `execute_tool(name, args)` qui ne lève jamais d'exception et qui renvoie à la place un JSON `{"error": "..."}` **explicite**.

**Principe important :** une erreur bien formulée renvoyée au LLM lui permet de **se corriger tout seul** à l'étape suivante (ex : « Run inconnu : x. Utilise list_runs pour voir les runs disponibles »). C'est une des grandes forces des agents.

Test rapide :
```python
execute_tool("outil_bidon", {})
execute_tool("get_run_summary", {"run": "run_inexistant"})
execute_tool("get_run_summary", {"mauvais_param": 1})
```

---

## Exercice 4 — Brancher un vrai modèle open source (30 min)

1. Installe Ollama : https://ollama.com/download
2. Télécharge un petit modèle qui supporte les outils :
   ```bash
   ollama pull qwen3:1.7b    # ~1,4 Go — défaut, adapté à un CPU sans GPU
   ollama pull qwen3:4b      # ~2,5 Go — plus fiable, plus lent
   ```
   Le « thinking » est désactivé par défaut (`"think": false`) pour gagner en vitesse ; `--think` pour le réactiver et comparer.
3. Lance :
   ```bash
   python agent.py --ollama "Fais-moi le bilan du dernier run"
   python agent.py --ollama --model qwen3:4b "Quels tests ont échoué hier et aujourd'hui ?"
   ```

⚠️ Tous les modèles ne savent pas appeler des outils : sur ollama.com, filtre la recherche sur la catégorie **Tools**.

**À observer et noter :**
- Le modèle suit-il le même chemin que le `MockLLM` ? Fait-il des étapes inutiles ?
- Pose une question **ambiguë** (« ça va les tests ? ») puis une question **hors sujet** (« quelle météo demain ? »). Que fait-il ?
- Compare `qwen3:1.7b` et `qwen3:4b` : nombre d'étapes, erreurs d'outil, qualité de la réponse.
- Change le `SYSTEM_PROMPT` (enlève « n'invente jamais un résultat ») : le comportement change-t-il ?

👉 Tu viens de découvrir les 3 leviers principaux d'un agent : **le modèle**, **le prompt système**, **les descriptions d'outils**.

---

## Exercice 5 — Humain dans la boucle (20 min)

Un agent qui **lit** des données, c'est sans risque. Un agent qui **agit** (crée un ticket, merge une MR, relance une pipeline…) doit être encadré.

1. Ajoute un outil `create_ticket(title, description)` qui écrit le ticket dans un fichier `tickets.json`.
2. Avant de l'exécuter, demande une confirmation avec `input()` : `Autoriser ? [o/N]`.
3. Si refus → renvoie au LLM `{"error": "Action refusée par l'utilisateur"}`.
4. Teste avec Ollama : `"Compare les deux derniers runs et crée un ticket pour chaque régression"`

C'est exactement ce que fait Claude Code / OpenCode quand il te demande la permission avant de lancer une commande.

---

## Corrigés

```bash
python solutions/agent_solution.py "Compare les deux derniers runs"
python solutions/agent_solution.py --ollama "Compare les deux derniers runs et crée un ticket pour chaque régression"
```

---

## Récap — ce que tu dois savoir expliquer à la fin

- [ ] Un agent = **LLM + outils + boucle + mémoire (historique)**
- [ ] Le LLM **demande** un appel d'outil, c'est le code qui **l'exécute**
- [ ] La boucle s'arrête quand le LLM répond **sans** `tool_calls` (ou quand on atteint la limite d'étapes)
- [ ] La **description** d'un outil est aussi importante que son code
- [ ] Les erreurs se **renvoient au LLM** au lieu de faire planter l'agent
- [ ] Les actions qui modifient le monde réel passent par une **validation humaine**
- [ ] Les petits modèles marchent, mais sont moins fiables : d'où l'importance des garde-fous

---

## Pour aller plus loin (idées d'exercices suivants)

1. **Parser un vrai `output.xml` Robot Framework** à la place des JSON (module `robot.api` : `ExecutionResult`).
2. **Outil `read_file`** sur ton projet de tests pour que l'agent propose un correctif de locator.
3. **Workflow vs agent :** recode le même bilan en enchaînement **fixe** (sans LLM qui décide), puis compare. Retiens : si les étapes sont toujours les mêmes, un workflow fixe est plus fiable et moins cher qu'un agent.
4. **MCP (Model Context Protocol) :** standard pour exposer des outils à n'importe quel agent. Transformer `tools.py` en serveur MCP est un bon exercice suivant.
5. **Multi-agents :** un agent « analyste » qui délègue à un agent « rédacteur de ticket ».
