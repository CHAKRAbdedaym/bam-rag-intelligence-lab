"""Machine à états RQ, contrôleurs asyncio parallèles et checkpoints durables."""

import asyncio
import hashlib
import json
import os
import time
import uuid
from datetime import UTC, datetime, timedelta

from pydantic import ValidationError
from redis import Redis

from .. import db
from ..gemini_errors import DEFAULT_MODEL, GenerationFailure, generation_failure
from . import agents, store, tools
from .schemas import (
    CONTROLLERS,
    TERMINAL,
    AgentDraft,
    AgentFinding,
    FinalDecision,
    RunRequest,
    Status,
    ValidationReport,
    identity,
    now,
)

LIMITATIONS = [
    "Corpus Bank Al-Maghrib arrêté à fin 2023 ; le droit actuel peut différer.",
    "Les cinq rôles utilisent des composants logiciels susceptibles de partager des biais ; aucune validation juridique indépendante.",
    "Les vérifications de support sémantique sont automatisées ; une décision importante nécessite une revue humaine.",
]


class StopRun(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def redis():
    return Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6388/0"))


def new_run(request, run_id=None):
    req = RunRequest.model_validate(request)
    created = datetime.now(UTC)
    return {
        "kind": "multiagent_run",
        "run_id": run_id or identity(),
        "request": req.model_dump(),
        "question": req.question,
        "status": Status.QUEUED,
        "created_at": created.isoformat(),
        "deadline": (created + timedelta(seconds=req.timeout_seconds)).isoformat(),
        "model": os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        "agent_timeout_seconds": min(
            180, max(10, int(os.getenv("MULTIAGENT_AGENT_TIMEOUT_SECONDS", "120")))
        ),
        "events": [],
        "evidence": [],
        "drafts": [],
        "reports": [],
        "findings": [],
        "calls": {},
        "searches": {},
        "iteration": 0,
        "cancel_requested": False,
        "result": None,
        "timing": {},
        "error": None,
        "execution": "real_provider",
    }


def finding(agent, iteration, description, claims=None, sources=None, severity="CRITIQUE"):
    return AgentFinding(
        finding_id=str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                json.dumps([agent, iteration, description, claims, sources], sort_keys=True),
            )
        ),
        agent_id=agent,
        iteration=iteration,
        severity=severity,
        verdict="FAIL",
        description=description,
        affected_claims=claims or [],
        supporting_source_ids=sources or [],
        proposed_correction="Corriger ou retirer cette affirmation ; conserver la preuve exacte.",
    ).model_dump()


def deterministic_checks(draft, evidence, iteration):
    """Provenance, citations littérales, page/article/loi et liens des options."""
    source = {e["source_id"]: e for e in evidence}
    findings = []
    for label in draft.source_ids:
        if label not in source:
            findings.append(finding(CONTROLLERS[0], iteration, "Source inventée : " + label))
    for claim in draft.legal_claims:
        if not claim.proofs:
            findings.append(
                finding(CONTROLLERS[0], iteration, "Affirmation sans preuve.", [claim.claim_id])
            )
        for proof in claim.proofs:
            hit = source.get(proof.source_id)
            valid = hit and hit.get("provenance_verified") and proof.quote in hit["source_text"]
            valid = valid and proof.page in {s["page"] for s in hit["source_offsets"]}
            if proof.article_number is not None:
                valid = valid and proof.article_number == hit.get("article_number")
            if proof.legal_reference is not None:
                valid = valid and proof.legal_reference == hit.get("legal_text_reference")
            if not valid:
                findings.append(
                    finding(
                        CONTROLLERS[0],
                        iteration,
                        "Preuve absente, citation non littérale, page, article ou loi incompatible.",
                        [claim.claim_id],
                        [proof.source_id],
                    )
                )
    claim_ids = {c.claim_id for c in draft.legal_claims}
    for option in draft.options:
        if not option.claim_ids or not set(option.claim_ids) <= claim_ids:
            findings.append(
                finding(
                    CONTROLLERS[0],
                    iteration,
                    "Option sans fondement juridique traçable : " + option.option_id,
                )
            )
    if draft.insufficient_evidence:
        findings.append(
            finding(
                CONTROLLERS[0], iteration, "Preuves déclarées insuffisantes.", severity="MAJEURE"
            )
        )
    if not draft.legal_claims:
        findings.append(
            finding(
                CONTROLLERS[0],
                iteration,
                "Aucune disposition juridique étayée.",
                severity="MAJEURE",
            )
        )
    return findings


def report_checks(report, draft, sent_ids):
    """Un PASS libre est insuffisant : support de chaque affirmation et couverture requise."""
    issues = []
    claims = {c.claim_id: c for c in draft.legal_claims}
    if not set(report.citations_checked) <= sent_ids:
        issues.append("Le contrôleur cite une source qu’il n’a pas reçue.")
    if any(not set(f.supporting_source_ids) <= sent_ids for f in report.findings):
        issues.append("Remarque du contrôleur fondée sur une source inconnue.")
    if report.agent_id == "reference_verifier_agent":
        assessments = {a.claim_id: a for a in report.claim_assessments}
        if len(assessments) != len(report.claim_assessments) or set(assessments) != set(claims):
            issues.append("Le contrôle sémantique ne couvre pas exactement chaque affirmation.")
        for key, a in assessments.items():
            allowed = {p.source_id for p in claims[key].proofs} if key in claims else set()
            if a.verdict != "SUPPORTED" or not a.source_ids or not set(a.source_ids) <= allowed:
                issues.append("Soutien documentaire non établi pour " + key)
        if not {p.source_id for c in draft.legal_claims for p in c.proofs} <= set(
            report.citations_checked
        ):
            issues.append("Toutes les citations essentielles n’ont pas été contrôlées.")
    if report.agent_id in {"synthesis_reviewer_agent", "completeness_research_agent"}:
        if set(report.questions_covered) != set(range(1, len(draft.subquestions) + 1)):
            issues.append("La résolution de toutes les sous-questions n’est pas établie.")
    return [
        finding(report.agent_id, report.iteration, message, severity="MAJEURE")
        for message in issues
    ]


def aggregate(findings):
    """Déduplique au sein d'un rôle ; préserve les désaccords entre rôles."""
    values = {}
    for f in findings:
        key = (
            f["agent_id"],
            f["severity"],
            f["verdict"],
            f["description"].strip().casefold(),
            tuple(sorted(f["affected_claims"])),
        )
        values.setdefault(key, f)
    return list(values.values())


def render(draft, question):
    """Finalisation déterministe : aucune nouvelle affirmation après la dernière vérification."""
    lines = ["Résumé exécutif", draft.summary, "Problématiques identifiées"]
    lines += [f"{i}. {q}" for i, q in enumerate(draft.subquestions, 1)]
    lines += [
        "Faits fournis",
        *draft.user_facts,
        "Hypothèses",
        *draft.assumptions,
        "Cadre documentaire — édition fin 2023",
    ]
    for c in draft.legal_claims:
        lines.append(c.text + " " + " ".join("[" + p.source_id + "]" for p in c.proofs))
    lines += ["Options étudiées"]
    for o in draft.options:
        lines += [
            o.title,
            "Conditions : " + " ; ".join(o.conditions),
            "Avantages : " + " ; ".join(o.advantages),
            "Risques : " + " ; ".join(o.risks),
            "Fondement : " + ", ".join(o.claim_ids),
            o.recommendation,
        ]
    lines += [
        "Risques et contraintes",
        *draft.risks,
        "Recommandation conditionnelle",
        draft.recommendation,
        "Informations manquantes",
        *draft.missing_information,
    ]
    return "\n\n".join(lines)


class Orchestrator:
    def __init__(self, run, model_call=None, search=None):
        self.run = run
        self.model_call = model_call or agents.call_model
        self.search = search or tools.retrieve_async
        self.clock_start = time.monotonic()
        remaining = (datetime.fromisoformat(run["deadline"]) - datetime.now(UTC)).total_seconds()
        self.end = self.clock_start + max(0, remaining)

    def check(self):
        if time.monotonic() >= self.end:
            raise StopRun(
                Status.TIMEOUT,
                "Délai global atteint, aucune validation prononcée après expiration.",
            )
        current = db.get(self.run["run_id"])
        if db.get(self.run["run_id"] + ":cancel") or (current and current.get("cancel_requested")):
            raise StopRun(Status.CANCELLED, "Analyse annulée à la demande de l’utilisateur.")

    def transition(self, status):
        self.check()
        self.run["status"] = status
        store.event(self.run, "state_changed", iteration=self.run["iteration"])

    async def guarded(self, awaitable):
        task = asyncio.create_task(awaitable)
        try:
            while not task.done():
                self.check()
                await asyncio.wait(
                    {task}, timeout=min(0.25, max(0.01, self.end - time.monotonic()))
                )
            self.check()
            return await task
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def lookup(self, query, origin, filters=None):
        key = hashlib.sha256(
            json.dumps(
                [
                    query,
                    filters,
                    self.run["request"]["selected_retrieval_method"],
                    self.run["request"]["selected_context_mode"],
                    self.run["request"]["top_k"],
                ],
                sort_keys=True,
            ).encode()
        ).hexdigest()
        saved = self.run["searches"].get(key)
        if saved and saved.get("status") == "completed":
            return saved["source_ids"]
        if not saved and len(self.run["searches"]) >= self.run["request"]["max_searches"]:
            return []
        if saved and saved.get("status") == "started":
            # Recherche en lecture seule : répétable après interruption, budget conservé.
            pass
        self.run["searches"][key] = {"query": query, "filters": filters, "status": "started"}
        store.event(
            self.run, "retrieval_started", origin, self.run["iteration"], input_reference=key
        )
        started = time.monotonic()
        result = await self.guarded(self.search(query, self.run["request"], filters))
        ids = tools.add_evidence(self.run, result, origin)
        self.run["searches"][key].update(status="completed", source_ids=ids, index=result["index"])
        store.event(
            self.run,
            "retrieval_completed",
            origin,
            self.run["iteration"],
            evidence_ids=ids,
            duration_ms=(time.monotonic() - started) * 1000,
            output_reference=key,
        )
        return ids

    async def llm(self, agent, iteration, payload):
        key = f"{iteration}:{agent}"
        saved = self.run["calls"].get(key)
        schema = agents.DraftContent if agent == "main_synthesis_agent" else agents.ReviewContent
        if saved and saved.get("status") == "completed":
            return schema.model_validate(saved["output"])
        # Un appel interrompu peut avoir été facturé : on n'oublie jamais son coût estimatif.
        count = sum(c.get("attempts", 0) for c in self.run["calls"].values())
        if count >= self.run["request"]["max_llm_calls"]:
            raise StopRun(Status.PARTIALLY_VALIDATED, "Budget d’appels LLM atteint.")
        attempts = saved.get("attempts", 0) if saved else 0
        if attempts >= 2:
            raise StopRun(
                Status.BLOCKED,
                "Deux tentatives déjà consommées pour cette étape ; reprise manuelle nécessaire.",
            )
        self.run["calls"][key] = {
            "status": "started",
            "attempts": attempts + 1,
            "input": payload,
            "output": None,
            "agent_id": agent,
        }
        store.event(
            self.run,
            "agent_started",
            agent,
            iteration,
            input_reference=key,
            evidence_ids=[e["source_id"] for e in payload["evidence"]],
        )
        started = time.monotonic()
        try:
            output, usage = await self.guarded(
                self.model_call(
                    agent,
                    payload,
                    self.run["model"],
                    min(
                        self.run.get("agent_timeout_seconds", 80),
                        max(0.1, self.end - time.monotonic()),
                    ),
                    6000 if agent == "main_synthesis_agent" else 4000,
                )
            )
        except ValidationError:
            self.run["calls"][key]["status"] = "malformed"
            store.event(self.run, "malformed_output", agent, iteration)
            if attempts == 0:
                return await self.llm(
                    agent,
                    iteration,
                    dict(
                        payload,
                        schema_correction="La sortie précédente était invalide ; respecter strictement le schéma JSON.",
                    ),
                )
            raise StopRun(
                Status.BLOCKED, "Sortie structurée invalide après correction du format."
            ) from None
        self.run["calls"][key].update(status="completed", output=output.model_dump(), usage=usage)
        store.event(
            self.run,
            "agent_completed",
            agent,
            iteration,
            output_reference=key,
            output=output.model_dump(),
            token_usage=usage,
            duration_ms=(time.monotonic() - started) * 1000,
        )
        return output

    def context(self):
        used, tokens, omitted = tools.evidence_context(
            self.run["evidence"], self.run["request"]["context_token_budget"]
        )
        return {
            "question": self.run["question"],
            "business_context": self.run["request"]["context"],
            "evidence": used,
            "evidence_tokens": tokens,
            "excluded_source_ids": omitted,
            "corpus_date": "fin 2023",
            "iteration": self.run["iteration"],
            "prior_findings": [f for f in self.run["findings"] if not f["resolved"]],
        }

    async def controller(self, agent, draft):
        iteration = draft.iteration
        existing = next(
            (
                r
                for r in self.run["reports"]
                if r["iteration"] == iteration and r["agent_id"] == agent
            ),
            None,
        )
        if existing:
            return ValidationReport.model_validate(existing)
        started = time.monotonic()
        if agent == "completeness_research_agent":
            # Recherche active, distincte du simple contrôle de texte, conservée au checkpoint.
            subquestion = draft.subquestions[(iteration - 1) % len(draft.subquestions)]
            query = ("Conditions, exceptions, obligations connexes : " + subquestion)[:4000]
            await self.lookup(query, agent)
        payload = dict(self.context(), draft=draft.model_dump())
        if agent == "completeness_research_agent":
            hints = [
                node for evidence in self.run["evidence"][:2] for node in tools.neighbors(evidence)
            ]
            payload["neighbor_article_hints"] = [
                {
                    k: node.get(k)
                    for k in (
                        "id",
                        "title",
                        "article_number",
                        "page_start",
                        "page_end",
                        "parent_id",
                    )
                }
                for node in hints
            ]
            store.event(
                self.run,
                "hierarchy_consulted",
                agent,
                iteration,
                output_reference="neighbor_article_hints",
                nodes=payload["neighbor_article_hints"],
            )

        content = await self.llm(agent, iteration, payload)
        findings = [
            AgentFinding(**f.model_dump(), agent_id=agent, iteration=iteration)
            for f in content.findings
        ]
        report = ValidationReport(
            **content.model_dump(exclude={"findings"}),
            findings=findings,
            run_id=self.run["run_id"],
            iteration=iteration,
            agent_id=agent,
            duration_ms=(time.monotonic() - started) * 1000,
        )
        checks = report_checks(report, draft, {e["source_id"] for e in payload["evidence"]})
        report.findings += [AgentFinding.model_validate(f) for f in checks]
        if checks:
            report.verdict = "FAIL"
        if agent == "completeness_research_agent":
            for request in content.retrieval_requests:
                filters = request.model_dump(exclude={"query"}, exclude_none=True)
                # Les filtres d'identifiants ne peuvent pas être inventés par le contrôleur.
                for key in ("legal_text_id", "section_id"):
                    if key in filters and not any(
                        e.get(key) == filters[key] for e in self.run["evidence"]
                    ):
                        raise ValueError("Filtre documentaire inconnu")
                count = len(self.run["searches"])
                found = await self.lookup(request.query, agent, filters or None)
                if found:
                    report.findings.append(
                        AgentFinding.model_validate(
                            finding(
                                agent,
                                iteration,
                                "De nouvelles preuves doivent être examinées dans une révision.",
                                sources=found,
                                severity="MAJEURE",
                            )
                        )
                    )
                    report.verdict = "FAIL"
                elif count >= self.run["request"]["max_searches"]:
                    report.findings.append(
                        AgentFinding.model_validate(
                            finding(
                                agent,
                                iteration,
                                "Recherche complémentaire demandée mais budget de recherches atteint.",
                                severity="MAJEURE",
                            )
                        )
                    )
                    report.verdict = "UNCERTAIN"
        self.run["reports"].append(report.model_dump())
        store.event(
            self.run,
            "validation_report",
            agent,
            iteration,
            verdict=report.verdict,
            findings=[f.model_dump() for f in report.findings],
            output_reference=f"reports:{iteration}:{agent}",
            duration_ms=report.duration_ms,
        )
        return report

    async def execute(self):
        run = self.run
        try:
            self.check()
            self.transition(Status.RETRIEVING)
            await self.lookup(
                run["question"]
                + (
                    "\nContexte entreprise : " + run["request"]["context"]
                    if run["request"]["context"]
                    else ""
                ),
                "initial_retrieval",
            )
            if not run["evidence"]:
                raise StopRun(Status.BLOCKED, "Aucun passage documentaire exploitable.")
            signatures = []
            validated = False
            for iteration in range(1, run["request"]["max_cycles"] + 1):
                run["iteration"] = iteration
                self.transition(Status.DRAFTING if iteration == 1 else Status.REVISING)
                draft = next(
                    (
                        AgentDraft.model_validate(d)
                        for d in run["drafts"]
                        if d["iteration"] == iteration
                    ),
                    None,
                )
                if draft is None:
                    content = await self.llm(
                        "main_synthesis_agent",
                        iteration,
                        dict(
                            self.context(),
                            previous_draft=run["drafts"][-1] if run["drafts"] else None,
                        ),
                    )
                    draft = AgentDraft(
                        **content.model_dump(), run_id=run["run_id"], iteration=iteration
                    )
                    run["drafts"].append(draft.model_dump())
                    store.event(
                        run,
                        "draft_produced" if iteration == 1 else "revision_produced",
                        "main_synthesis_agent",
                        iteration,
                        output_reference=draft.draft_id,
                        draft=draft.model_dump(),
                    )
                for request in draft.retrieval_requests:
                    filters = request.model_dump(exclude={"query"}, exclude_none=True)
                    for key in ("legal_text_id", "section_id"):
                        if key in filters and not any(
                            e.get(key) == filters[key] for e in run["evidence"]
                        ):
                            raise ValueError("Filtre documentaire demandé par le principal inconnu")
                    await self.lookup(request.query, "main_synthesis_agent", filters or None)
                sent_ids = {
                    e["source_id"]
                    for e in self.run["calls"][f"{iteration}:main_synthesis_agent"]["input"][
                        "evidence"
                    ]
                }
                deterministic = deterministic_checks(
                    draft, [e for e in run["evidence"] if e["source_id"] in sent_ids], iteration
                )
                if run["request"]["configuration"] == "baseline":
                    run["findings"] += deterministic
                    raise StopRun(
                        Status.PARTIALLY_VALIDATED,
                        "Baseline mono-agent : contrôles croisés non exécutés.",
                    )
                self.transition(Status.VALIDATING)
                # Les quatre contrôles démarrent ensemble. Une erreur annule le groupe sans perdre les rapports déjà sauvegardés.
                tasks = [asyncio.create_task(self.controller(a, draft)) for a in CONTROLLERS]
                try:
                    reports = await asyncio.gather(*tasks)
                finally:
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)
                current = aggregate(
                    deterministic + [f.model_dump() for r in reports for f in r.findings]
                )
                # Seul le contrôleur auteur peut déclarer son ancienne remarque résolue.
                for old in run["findings"]:
                    report = next((r for r in reports if r.agent_id == old["agent_id"]), None)
                    if report and old["finding_id"] in report.resolved_finding_ids:
                        old["resolved"] = True
                        store.event(
                            run,
                            "finding_resolved",
                            report.agent_id,
                            iteration,
                            output_reference=old["finding_id"],
                        )
                run["findings"] = list(
                    {f["finding_id"]: f for f in run["findings"] + current}.values()
                )
                blocking = [
                    f
                    for f in current
                    if f["severity"] in {"CRITIQUE", "MAJEURE"} and f["verdict"] != "PASS"
                ]
                unresolved_old = [
                    f
                    for f in run["findings"]
                    if f["iteration"] < iteration
                    and not f["resolved"]
                    and f["severity"] in {"CRITIQUE", "MAJEURE"}
                    and f["verdict"] != "PASS"
                ]
                validated = (
                    all(r.verdict == "PASS" for r in reports)
                    and not blocking
                    and not unresolved_old
                )
                store.event(
                    run,
                    "validation_decision",
                    iteration=iteration,
                    verdict="PASS" if validated else "REVISION_REQUIRED",
                    findings=current,
                )
                if validated:
                    break
                signature = hashlib.sha256(
                    json.dumps(
                        sorted((f["agent_id"], f["description"]) for f in blocking),
                        ensure_ascii=False,
                    ).encode()
                ).hexdigest()
                if signature in signatures:
                    raise StopRun(
                        Status.PARTIALLY_VALIDATED,
                        "Absence de progression : mêmes anomalies bloquantes.",
                    )
                signatures.append(signature)
            self.transition(Status.FINALIZING)
            self.finish(
                Status.VALIDATED if validated else Status.PARTIALLY_VALIDATED,
                "Contrôles croisés terminés." if validated else "Nombre maximal de cycles atteint.",
            )
        except StopRun as stop:
            self.finish(stop.status, stop.message)
        except asyncio.CancelledError:
            self.finish(Status.CANCELLED, "Exécution annulée.")
        except Exception as exc:  # noqa: BLE001 — frontière worker, aucun texte sensible du fournisseur.
            failure = generation_failure(exc)
            if isinstance(exc, agents.MissingKeyError):
                failure = GenerationFailure(
                    "Clé Gemini absente ; preuves conservées, génération multi-agents non exécutée.",
                    "GEMINI_KEY_MISSING",
                )
            if isinstance(exc, tools.RetrievalUnavailable):
                failure = GenerationFailure(
                    "Le moteur documentaire est indisponible ou sa connexion a été interrompue. Aucun diagnostic Gemini n’est déduit de cette erreur.",
                    "RETRIEVAL_UNAVAILABLE",
                )
            run["error"] = failure.event()
            self.finish(
                Status.BLOCKED
                if failure.provider_http_status
                or isinstance(exc, (ValueError, tools.RetrievalUnavailable))
                else Status.FAILED,
                failure.error
                if not isinstance(exc, ValueError) or isinstance(exc, agents.MissingKeyError)
                else "Données ou sources invalides ; consulter les contrôles documentaires.",
            )
        return run

    def finish(self, status, message):
        run = self.run
        if status == Status.VALIDATED:
            self.check()
        run["status"] = status
        run["stop_reason"] = message
        run["finished_at"] = now()
        duration = (
            datetime.fromisoformat(run["finished_at"]) - datetime.fromisoformat(run["created_at"])
        ).total_seconds() * 1000
        run["timing"]["total_duration_ms"] = duration
        # Durées murales par état ; les quatre contrôleurs parallèles ne sont jamais additionnés.
        stages = [e for e in run["events"] if e["event_type"] == "state_changed"]
        stage_ms = {}
        for index, item in enumerate(stages):
            end = stages[index + 1]["timestamp"] if index + 1 < len(stages) else run["finished_at"]
            elapsed = max(
                0,
                (
                    datetime.fromisoformat(end) - datetime.fromisoformat(item["timestamp"])
                ).total_seconds()
                * 1000,
            )
            stage_ms[item["status"]] = stage_ms.get(item["status"], 0) + elapsed
        run["timing"].update(
            retrieval_ms=stage_ms.get("RETRIEVING"),
            initial_analysis_ms=stage_ms.get("DRAFTING"),
            controls_wall_ms=stage_ms.get("VALIDATING"),
            revision_ms=stage_ms.get("REVISING"),
            finalization_ms=stage_ms.get("FINALIZING"),
            additional_searches=max(0, len(run["searches"]) - 1),
        )

        # Même interrompus, les contrôles déjà rendus restent visibles dans la synthèse provisoire.
        known = {f["finding_id"] for f in run["findings"]}
        for report in run["reports"]:
            for item in report["findings"]:
                if item["finding_id"] not in known:
                    run["findings"].append(item)
                    known.add(item["finding_id"])
        if run["drafts"]:
            draft = AgentDraft.model_validate(run["drafts"][-1])
            # Vérification finale identique aux contrôles de provenance de la version examinée.
            last_checks = deterministic_checks(draft, run["evidence"], draft.iteration)
            if last_checks:
                if status == Status.VALIDATED:
                    run["status"] = status = Status.PARTIALLY_VALIDATED
                known = {f["finding_id"] for f in run["findings"]}
                run["findings"] += [f for f in last_checks if f["finding_id"] not in known]
            unresolved = [
                AgentFinding.model_validate(f)
                for f in run["findings"]
                if not f["resolved"] and f["verdict"] != "PASS"
            ]
            claims = {c.claim_id: c for c in draft.legal_claims}
            matrix = [
                {
                    "option_id": o.option_id,
                    "title": o.title,
                    "conditions": o.conditions,
                    "advantages": o.advantages,
                    "risks": o.risks,
                    "missing_information": o.missing_information,
                    "claim_ids": o.claim_ids,
                    "source_ids": sorted(
                        {
                            p.source_id
                            for cid in o.claim_ids
                            if cid in claims
                            for p in claims[cid].proofs
                        }
                    ),
                }
                for o in draft.options
            ]
            usage = {key: c.get("usage", {}) for key, c in run["calls"].items()}
            result = FinalDecision(
                run_id=run["run_id"],
                question=run["question"],
                status=status,
                final_answer=render(draft, run["question"]),
                options=draft.options,
                resolved_problems=[
                    AgentFinding.model_validate(f) for f in run["findings"] if f["resolved"]
                ],
                unresolved_problems=unresolved,
                evidence=run["evidence"],
                risks=draft.risks,
                limitations=LIMITATIONS + [message],
                visual_summary={"type": "decision_matrix", "rows": matrix},
                validation_summary={
                    "software_verdict_only": True,
                    "controllers": CONTROLLERS,
                    "executed": [
                        r["agent_id"] for r in run["reports"] if r["iteration"] == draft.iteration
                    ],
                    "human_validated": False,
                    "covered_subquestions": draft.addressed_subquestions,
                },
                total_duration_ms=duration,
                iterations=draft.iteration,
                model_usage={
                    "calls": usage,
                    "attempts": sum(c.get("attempts", 0) for c in run["calls"].values()),
                    "tokens_known": sum(
                        c.get("usage", {}).get("total_tokens") or 0 for c in run["calls"].values()
                    ),
                    "unknown_usage_calls": sum(
                        not c.get("usage", {}).get("total_tokens") for c in run["calls"].values()
                    ),
                },
            )
            run["result"] = result.model_dump()
        store.event(
            run,
            "final_synthesis"
            if status in {Status.VALIDATED, Status.PARTIALLY_VALIDATED}
            else "run_stopped",
            "main_synthesis_agent",
            run["iteration"],
            verdict=str(status),
            output_reference="result",
            result=run.get("result"),
            duration_ms=duration,
        )


def execute_run(run_id):
    """Verrou Redis par analyse ; les appels terminés sont repris depuis PostgreSQL."""
    connection = redis()
    lock = connection.lock("bam:ma:run:" + run_id, timeout=930, blocking_timeout=0)
    if not lock.acquire(blocking=False):
        return {"status": "ALREADY_RUNNING"}
    try:
        run = store.get(run_id)
        if run["status"] in TERMINAL:
            return {"status": run["status"]}
        return {"run_id": run_id, "status": asyncio.run(Orchestrator(run).execute())["status"]}
    finally:
        if lock.owned():
            lock.release()
