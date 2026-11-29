import logging
from pathlib import Path
from uuid import uuid4

import yaml
from fastapi import HTTPException

from api.models.schemas import AgentResponse, SkillTrace, StoredBracket
from api.services.bracket_engine import build_bracket, normalize_participants, seed_participants
from api.services.jira_service import automatic_sync_for, authorize_sync, issue_for, needs_sync, sync_issue
from api.services.tournament_access import organizer_id

SKILLS = Path(__file__).resolve().parents[2] / ".github" / "skills"
BRACKET = "bracket-architect"
JIRA = "jira-sync-coordinator"
ISSUES_PER_SYNC = 4
logger = logging.getLogger(__name__)


def load_rules(name):
    try:
        document = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        start, frontmatter, _ = document.split("---", 2)
        data = yaml.safe_load(frontmatter)
        rules = data["metadata"]
        if start or data["name"] != name or not data["description"]:
            raise ValueError("Invalid skill metadata")
        if name == BRACKET:
            if rules["deduplicate"] not in {"true", "false"} or rules["seeding"] not in {"random", "input", "reverse-input"}:
                raise ValueError("Invalid bracket rules")
        elif not all(isinstance(rules[key], str) and rules[key].strip()
                     for key in ("label", "early-priority", "semifinal-priority", "final-priority")):
            raise ValueError("Invalid Jira rules")
        return rules
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, yaml.YAMLError):
        raise HTTPException(500, f"Configuración inválida de la skill {name}.") from None


def create_bracket(payload):
    rules = load_rules(BRACKET)
    try:
        participants = normalize_participants(payload.participants, rules["deduplicate"] == "true")
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    participants = seed_participants(participants, rules["seeding"])
    size, matches = build_bracket(participants)
    return StoredBracket(
        id=uuid4(), name=payload.name, participants=participants,
        size=size, byes=size - len(participants), matches=matches,
    )


def sync_automatically(db, tournament_id, match_ids):
    try:
        rules = load_rules(JIRA)
        for match_id in match_ids:
            for _ in range(3):
                result = sync_issue(db, tournament_id, match_id, rules, include_completed=True)
                if result.state in {"rejected", "review"} and not result.jira_key:
                    return
                if result.state not in {"stale", "deferred"}:
                    break
    except HTTPException as exc:
        logger.warning("Sincronización automática de Jira interrumpida (HTTP %s).", exc.status_code)


def schedule_auto_sync(tasks, db, bracket, recorded_match_id=None):
    if not automatic_sync_for(organizer_id(bracket)):
        return
    pending = [match.id for match in bracket.matches if needs_sync(
        match, include_completed=match.id == recorded_match_id or bool(match.jira_error),
    )]
    if pending:
        tasks.add_task(sync_automatically, db, bracket.id, pending)


def process_agent(db, request, write_key, bracket):
    if bracket.status != "started":
        raise HTTPException(409, "Primero inicia el torneo para generar su llave.")
    rules = load_rules(BRACKET)
    size, expected = build_bracket(bracket.participants)
    actual_openers = [match.players for match in bracket.matches if match.round == 1]
    matches_draw = actual_openers == [match.players for match in expected if match.round == 1]
    if not matches_draw:
        # Older reverse-input brackets stored the original entry order.
        _, reversed_draw = build_bracket(bracket.participants[::-1])
        matches_draw = actual_openers == [match.players for match in reversed_draw if match.round == 1]
    trace = [SkillTrace(skill=BRACKET, rules=rules, outcome={
        "participants": len(bracket.participants), "size": bracket.size, "byes": bracket.byes,
        "valid_counts": size == bracket.size and len(bracket.matches) == size - 1
        and sum(match.status == "bye" for match in bracket.matches) == bracket.byes == size - len(bracket.participants),
        "opening_round_matches_current_seeding": matches_draw,
    })]
    issues = []
    if request.action != "inspect":
        rules = load_rules(JIRA)
        enabled = request.action == "sync" and authorize_sync(write_key)
        attempted = 0
        for match in bracket.matches:
            include_completed = bool(match.jira_error)
            should_sync = needs_sync(match, include_completed)
            if match.status != "ready" and not should_sync:
                continue
            issue = issue_for(bracket, match, rules)
            if not should_sync:
                issue.state, issue.message = match.jira_state, match.jira_error
            elif request.action == "sync":
                if not enabled:
                    issue.state = "unconfigured"
                elif attempted >= ISSUES_PER_SYNC:
                    issue.state = "deferred"
                else:
                    attempted += 1
                    issue = sync_issue(db, bracket.id, match.id, rules, include_completed)
            else:
                issue.message = match.jira_error
            issues.append(issue)
        trace.append(SkillTrace(skill=JIRA, rules=rules, outcome={
            "action": request.action, "eligible": len(issues), "skipped": len(bracket.matches) - len(issues),
            "states": {state: sum(issue.state == state for issue in issues)
                       for state in sorted({issue.state for issue in issues})},
        }))
    return AgentResponse(tournament_id=bracket.id, applied_skills=[item.skill for item in trace],
                         agent_trace=trace, issues=issues)
