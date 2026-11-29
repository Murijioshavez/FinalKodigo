import hmac
from urllib.parse import quote

import httpx
from fastapi import HTTPException

from api.core.config import settings
from api.core.database import find_match
from api.models.schemas import IssueResult


def jira_configured(config):
    return all((config.jira_url, config.jira_email, config.jira_project_key,
                config.jira_api_token.get_secret_value()))


def automatic_sync_enabled():
    config = settings()
    return (config.jira_auto_sync and jira_configured(config)
            and (not config.vercel or bool(config.jira_auto_sync_owner_ids)))


def automatic_sync_for(owner_id):
    return automatic_sync_enabled() and (
        not settings().jira_auto_sync_owner_ids or owner_id in settings().jira_auto_sync_owner_ids
    )


def authorize_sync(supplied: str | None):
    config = settings()
    token = config.jira_api_token.get_secret_value()
    write_key = config.jira_write_key.get_secret_value()
    if not jira_configured(config) or not write_key:
        return False
    if write_key == token or write_key.startswith("JIRA_API_TOKEN="):
        raise HTTPException(503, "Configura una JIRA_WRITE_KEY independiente del token de Atlassian.")
    if not hmac.compare_digest((supplied or "").encode(), write_key.encode()):
        raise HTTPException(403, "Clave de Bracketmaker incorrecta. Usa el valor de JIRA_WRITE_KEY del archivo .env.")
    return True


def issue_for(bracket, match, rules):
    rounds_left = bracket.size.bit_length() - 1 - match.round
    phase = {0: "Final", 1: "Semifinal", 2: "Cuartos"}.get(rounds_left, f"Ronda {match.round}")
    priority_key = {0: "final-priority", 1: "semifinal-priority"}.get(rounds_left, "early-priority")
    first, second = (player or "Por definir" for player in match.players)
    summary = f"{bracket.name} | {phase} | {first} vs {second}"
    return IssueResult(
        match_id=match.id, summary=summary[:255], priority=rules[priority_key],
        labels=[rules["label"], f"round-{match.round}", f"bm-{bracket.id}-{match.id}"],
        jira_key=match.jira_key,
    )


def send_issue(bracket, match, issue):
    config = settings()
    text = f"Torneo {bracket.id} · {issue.match_id} · {issue.summary}"
    if match.winner:
        text += f" · Ganador: {match.winner}"
    elif match.status == "pending":
        text += " · Enfrentamiento pendiente tras corregir un resultado."
    key = match.jira_key
    retry_state = "stale" if key else "new"
    fields = {
        "summary": issue.summary,
        "description": {"type": "doc", "version": 1, "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": text}]}
        ]},
    }
    endpoint = config.jira_url.rstrip("/") + "/rest/api/3/issue"
    auth = (config.jira_email, config.jira_api_token.get_secret_value())
    try:
        if key:
            response = httpx.put(f"{endpoint}/{quote(key, safe='')}", auth=auth, json={"fields": fields}, timeout=5)
        else:
            fields.update(project={"key": config.jira_project_key}, issuetype={"name": config.jira_issue_type},
                          labels=issue.labels, priority={"name": issue.priority})
            response = httpx.post(endpoint, auth=auth, json={"fields": fields}, timeout=5)
        if response.status_code in {400, 401, 403, 404, 422, 429}:
            return retry_state, key, f"Jira rechazó el envío (HTTP {response.status_code})."
        response.raise_for_status()
        confirmed_key = key or response.json()["key"]
        if not isinstance(confirmed_key, str) or not confirmed_key:
            raise ValueError("Jira did not return an issue key")
        return "created", confirmed_key, None
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        if key:
            return "stale", key, "No se pudo actualizar el issue. Se puede reintentar."
        return "review", None, "Resultado incierto. Verifica en Jira usando la etiqueta del partido."


def needs_sync(match, include_completed=False):
    if match.jira_key:
        return match.jira_state == "stale"
    return match.jira_state == "new" and (match.status == "ready"
                                          or (include_completed and match.status == "completed"))


def sync_issue(db, tournament_id, match_id, rules, include_completed=False):
    bracket, revision = db.get(tournament_id)
    match = find_match(bracket, match_id)
    issue = issue_for(bracket, match, rules)
    if not needs_sync(match, include_completed):
        return issue.model_copy(update={"state": match.jira_state if match.jira_state != "new" else "skipped",
                                        "jira_key": match.jira_key})
    snapshot = (match.players, match.status, match.winner)
    match.jira_error = None
    match.jira_state = "sending"
    if not db.save(bracket, revision):
        return issue.model_copy(update={"state": "deferred", "message": "El torneo cambió. Vuelve a solicitar la sincronización."})
    state, key, message = send_issue(bracket, match, issue)
    for _ in range(5):
        current, revision = db.get(tournament_id)
        match = find_match(current, issue.match_id)
        changed = snapshot != (match.players, match.status, match.winner)
        match.jira_state = "stale" if state == "created" and changed else state
        match.jira_key, match.jira_error = key, message
        if db.save(current, revision):
            result_state = "rejected" if message and state in {"new", "stale"} else match.jira_state
            return issue.model_copy(update={"state": result_state, "jira_key": key, "message": message})
    return issue.model_copy(update={"state": "review", "jira_key": key,
                                    "message": "No se pudo registrar el resultado. Revisa Jira antes de reintentar."})

