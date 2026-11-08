# Correction de la génération Gemini — 8 novembre 2026

## Cause exacte

L’appel réel via Google GenAI 3.0.0 avec `gemini-2.5-flash` renvoyait **HTTP 404, NOT_FOUND** : « This model models/gemini-2.5-flash is no longer available to new users. » Le fournisseur recommandait 3.8 Flash. L’authentification et `models.get/list` réussissaient, avec `generateContent` dans `supported_actions` : ces métadonnées ne prouvaient donc pas l’accès effectif à la génération.

Le backend capturait toute exception sans journaliser son code et renvoyait le même message générique. Le navigateur recevait correctement cet événement NDJSON d’erreur sous HTTP 200, statut déjà envoyé au début du flux. Il ne s’agissait pas d’une clé absente, d’un défaut de transmission de `.env.local` ou d’une preuve de quota épuisé.

## Vérifications et modèle retenu

- `.env.local` est bien transmis au backend et au worker par `env_file`. La clé y est présente, sans exposition de sa valeur. Aucun proxy HTTP/HTTPS/ALL_PROXY n’est configuré dans le backend.
- Le projet est indiqué **Free**, confirmation explicite de l’utilisateur. Les tarifs officiels proposent une entrée/sortie gratuite pour le modèle retenu : https://ai.google.dev/gemini-api/docs/pricing#gemini-3.6-flash.
- 3.8 Flash, recommandé par Google, a rencontré des délais de lecture de 30 puis 60 secondes lors des essais limités. Cela n’établit ni une erreur de clé ni un quota épuisé. Il n’est pas retenu et aucun retry aveugle supplémentaire n’est prévu.
- **`gemini-3.6-flash`**, modèle stable et compatible `generateContent`, répond réellement. Configuration `.env`, `.env.local`, `.env.example` et valeur par défaut Python alignées. Pas de bascule silencieuse entre modèles pendant une expérience.
- Aucune activation de facturation, aucun abonnement ou outil Google Search payant. La confirmation Free est déclarée par l’utilisateur, pas inventée à partir de la présence de la clé.

## Corrections

`backend/app/gemini_errors.py` distingue clé invalide, permissions, modèle inaccessible, quota, paramètres invalides, proxy, réseau/TLS/DNS, délai, service indisponible, réponse vide et erreur de flux. Codes et statut Google sont transmis au frontend et journalisés sans clé, prompt, texte juridique ou message fournisseur brut. Les exceptions `httpx2` sont prises en charge : ce transport du SDK utilise des classes différentes de celles de `httpx`.

Retries limités à deux tentatives pour 500/502/503/504 ; pas de retry automatique sur 400/401/403/404/429. Délai HTTP 60 secondes ; délai proxy Next.js existant 180 secondes. Clients SDK fermés en fin de génération. Un flux vide n’est pas enregistré comme une réponse réussie. Le niveau de raisonnement des modèles Gemini 3 est `low`, avec 1500 tokens de sortie ; les comparaisons enregistrent ce paramètre.

`frontend/src/lib/generation-stream.ts` lit les octets UTF-8 fragmentés, la dernière ligne sans saut et le marqueur final `done`. Une coupure avant `done` est explicitement signalée. Les messages français affichent le code diagnostic et, lorsqu’il existe, le statut Google. Sources et texte déjà reçus restent visibles ; une génération en échec n’est pas persistée comme un échange réussi.

## Preuves réelles

- `experiments/gemini-minimal-3.6.json` : Bonjour, deux événements SDK, **1,868 s**.
- `experiments/browser-gemini-real-check.json` : une vraie requête Next.js → FastAPI → retrieval Qdrant → Gemini → navigateur, **3,418 s**, cinq événements NDJSON, dont trois textuels.
- Réponse : « D'après les sources fournies, l'objectif principal de Bank Al-Maghrib est de maintenir la stabilité des prix [S3]. »
- [S3] est effectivement fourni au modèle ; texte source, **loi 40-17, article 6, page PDF 21** contrôlés. Citation cliquable vérifiée, réponse persistée dans PostgreSQL et réouverte après rechargement. Conversation réelle conservée, aucune réponse simulée dans cette preuve.
- Captures `browser-gemini-real-answer.png` et `browser-gemini-real-citation.png`.

Incident de l’outil QA conservé dans le suivi : CDP `Network.getResponseBody` ne permettait pas de lire le flux fetch dans ce contexte. Le test utilise maintenant `Response.clone()` dans la page pour observer le vrai flux, sans mock ni réponse réseau substituée. Une première question ajoutait une instruction de mise en forme au texte recherché ; ses passages ne supportaient pas la réponse et Gemini s’est abstenu. La vérification finale utilise la question canonique seule.

## Tests et périmètre

```bash
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -q
.venv/bin/ruff check backend
.venv/bin/ruff format --check backend
node --experimental-strip-types --test frontend/tests/generation-stream.test.ts
.venv/bin/python scripts/browser_gemini_stream_check.py
.venv/bin/python scripts/browser_errors_check.py
.venv/bin/python scripts/browser_rag_check.py
PYTHONPATH=backend .venv/bin/python scripts/integration.py
PYTHONPATH=backend .venv/bin/python scripts/check_chat_with_mock.py
```

96 tests backend réussis, cinq tests frontend NDJSON réussis ; six erreurs Chromium injectées et sept erreurs historiques contrôlées. Les erreurs de quota/clé/réseau sont simulées pour tester leur affichage, pas présentées comme des échecs réels Google. Le test RAG réel est séparé des mocks. Builds Docker backend/worker/frontend et TypeScript strict réussis. Six index complets et enregistrements scientifiques conservés ; comparaison avant/après et SHA-256 du code déployé dans `gemini-fix-preservation-check.json`.

Pour un diagnostic sans génération : `.venv/bin/python scripts/check_gemini.py`. Après confirmation du plan gratuit uniquement : ajouter `--generate --free-tier-confirmed`. Ce dernier effectue une requête minimale, sans retry. Pour le parcours navigateur réel : `scripts/browser_gemini_real_check.py --free-tier-confirmed`. Ne pas répéter ces appels inutilement.

La réussite d’une question ne certifie pas toutes les réponses, ne remplace pas la revue humaine du dataset et ne valide pas une comparaison générative complète à trois réponses. Les résultats scientifiques antérieurs de retrieval conservent leurs versions et leurs mesures.
