import unicodedata
from random import SystemRandom

from api.models.schemas import MatchNode


def normalize_name(name: str) -> str:
    return " ".join(unicodedata.normalize("NFC", name).split())


def normalize_participants(participants: list[str], deduplicate: bool) -> list[str]:
    cleaned = []
    seen = set()
    for name in participants:
        name = normalize_name(name)
        key = name.casefold()
        if key in seen:
            if deduplicate:
                continue
            raise ValueError("Hay participantes duplicados.")
        seen.add(key)
        cleaned.append(name)
    if len(cleaned) < 3:
        raise ValueError("Se requieren al menos tres participantes distintos.")
    return cleaned


def seed_participants(participants: list[str], seeding: str) -> list[str]:
    if seeding == "random":
        return SystemRandom().sample(participants, len(participants))
    if seeding == "reverse-input":
        return participants[::-1]
    return participants


def seed_order(size: int) -> list[int]:
    seeds = [1, 2]
    while len(seeds) < size:
        complement = len(seeds) * 2 + 1
        seeds = [slot for seed in seeds for slot in (seed, complement - seed)]
    return seeds


def build_bracket(participants: list[str]) -> tuple[int, list[MatchNode]]:
    size = 1 << (len(participants) - 1).bit_length()
    seeds = seed_order(size)
    slots = [participants[seed - 1] if seed <= len(participants) else None for seed in seeds]
    matches = []
    for position in range(size // 2):
        players = tuple(slots[position * 2:position * 2 + 2])
        bye = None in players
        matches.append(MatchNode(
            id=f"r1-m{position + 1}", round=1, position=position + 1,
            players=players, status="bye" if bye else "ready",
            winner=next((player for player in players if player), None) if bye else None,
        ))
    for round_number in range(2, size.bit_length()):
        for position in range(1, (size >> round_number) + 1):
            sources = (f"r{round_number - 1}-m{2 * position - 1}", f"r{round_number - 1}-m{2 * position}")
            matches.append(MatchNode(
                id=f"r{round_number}-m{position}", round=round_number, position=position,
                players=(None, None), sources=sources, status="pending",
            ))
    advance_winners(matches)
    return size, matches


def advance_winners(matches: list[MatchNode]) -> None:
    by_id = {match.id: match for match in matches}
    for match in matches:
        if not match.sources:
            continue
        players = tuple(by_id[source].winner for source in match.sources)
        if players != match.players:
            match.players = players
            match.winner = None
            match.status = "ready" if all(players) else "pending"
            mark_jira_changed(match)


def mark_jira_changed(match: MatchNode) -> None:
    if match.jira_state == "created":
        match.jira_state = "stale"
    if match.jira_state != "review":
        match.jira_error = None
