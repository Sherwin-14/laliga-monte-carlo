"""Pure parsing helpers for the PlayerElo source."""

from laliga_ingest.exceptions import ValidationError

RADAR_AXES = (
    "Possession",
    "Chance Creation",
    "Attacking",
    "Dribbling",
    "Pressing & Duels",
    "Discipline",
)


def derive_search_token(name: str) -> str:
    """Return a PlayerElo search token: the surname, lowercased.

    The surname is the most distinctive name substring. Accents are preserved so
    a name like "Mbappé" still matches case-insensitively.
    """
    return name.split()[-1].lower()


def extract_player_id(payload) -> dict | None:
    """Return ``{"id", "name", "team", "league"}`` from a search response.

    The players list endpoint returns a bare JSON array of rows shaped
    ``{"player_id": str, "player_name": str, "current_team": str, ...}``; the
    highest-Elo match comes first. Returns ``None`` when nothing matches.
    """
    if not isinstance(payload, list) or not payload:
        return None
    row = payload[0]
    return {
        "id": row.get("player_id"),
        "name": row.get("player_name"),
        "team": row.get("current_team"),
        "league": row.get("current_league"),
    }


def extract_radar(style: dict) -> dict[str, float | None]:
    """Return the style radar's six axes as a name -> value mapping.

    The ``style`` payload carries ``radar.stats`` (axis names) and ``radar.z``
    (the matching values). Missing axes become ``None``.
    """
    radar = (style or {}).get("radar") or {}
    stats = radar.get("stats") or []
    z = radar.get("z") or []
    by_name = dict(zip(stats, z))
    return {axis: by_name.get(axis) for axis in RADAR_AXES}


def flatten_player(scorer: dict, found: dict, value: dict, style: dict) -> dict:
    """Flatten one scorer's value and style into a single flat row.

    ``scorer`` is a row from the football-data.org raw scorers table (``name``,
    ``team``, ``goals``); ``found`` is the resolved PlayerElo id; ``value`` and
    ``style`` are the parsed PlayerElo responses. Missing fields become
    ``None``.
    """
    radar = extract_radar(style)
    return {
        "player_id": found["id"],
        "player_name": scorer["name"],
        "team_name": scorer["team"],
        "goals": scorer["goals"],
        "playerelo_team": found["team"],
        "playerelo_league": found["league"],
        "elo": (value or {}).get("elo"),
        "estimated_value": (value or {}).get("estimated_value"),
        "age": (value or {}).get("age"),
        "position": (value or {}).get("position"),
        "style_label": (style or {}).get("label"),
        "style_pos": (style or {}).get("pos"),
        "style_possession": radar["Possession"],
        "style_chance_creation": radar["Chance Creation"],
        "style_attacking": radar["Attacking"],
        "style_dribbling": radar["Dribbling"],
        "style_pressing_duels": radar["Pressing & Duels"],
        "style_discipline": radar["Discipline"],
    }


def extract_opportunities(payload) -> list[dict]:
    """Return the club shortlist from an opportunities response.

    Raises:
        ValidationError: If ``payload["clubs"]`` is not a list.
    """
    clubs = (payload or {}).get("clubs")
    if not isinstance(clubs, list):
        raise ValidationError(
            f"field 'clubs': expected a list, got {type(clubs).__name__}"
        )
    return clubs


def flatten_opportunity(player_id: str, player_name: str, club: dict) -> dict:
    """Flatten one destination club from an opportunities shortlist.

    Keeps the fields the dashboard needs: club name, the overall ``score`` and
    pure ``fit_score``, the move ``classification``, the leading ``reason``, and
    the Elo ``step`` up/down.
    """
    reasons = club.get("reasons") or []
    return {
        "player_id": player_id,
        "player_name": player_name,
        "club_name": club.get("club_name"),
        "score": club.get("score"),
        "fit_score": club.get("fit_score"),
        "classification": club.get("classification"),
        "reason": reasons[0] if reasons else None,
        "step": club.get("step"),
    }
