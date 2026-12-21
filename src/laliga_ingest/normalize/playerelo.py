"""Pure parsing, validation, and resolution helpers for the PlayerElo source."""

import unicodedata
from itertools import chain
from typing import Any

from laliga_ingest.exceptions import ValidationError

RADAR_AXES = (
    "Possession",
    "Chance Creation",
    "Attacking",
    "Dribbling",
    "Pressing & Duels",
    "Discipline",
)
LA_LIGA_LEAGUE_NAME = "La Liga"
TEAM_MAPPING_REQUIRED_COLUMNS = (
    "fdorg_team_id",
    "playerelo_team_id",
    "team_name",
    "playerelo_team_name",
)
OPPORTUNITY_FACTORS = (
    "success_fit",
    "level_fit",
    "gap",
    "role_fit",
    "playing_time",
    "style",
)
FACTOR_METRICS = ("weight", "value", "contribution")


def normalize_name(name: str | None) -> str:
    """Return a lowercase, accent-free, punctuation-collapsed name.

    Args:
        name: A name from either source; may be empty or ``None``.

    Returns:
        The normalized name, with runs of non-alphanumeric characters turned
        into single spaces.
    """
    if not name:
        return ""
    decomposed = unicodedata.normalize("NFKD", name)
    accent_free = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    cleaned = "".join(
        char if char.isalnum() else " " for char in accent_free.lower()
    )
    return " ".join(cleaned.split())


def surname_token(name: str | None) -> str:
    """Return the normalized surname (last token) of ``name``.

    Args:
        name: A player name.

    Returns:
        The last normalized token, or an empty string when there is no name.
    """
    tokens = normalize_name(name).split()
    return tokens[-1] if tokens else ""


def derive_search_token(name: str) -> str:
    """Return a PlayerElo search token: the surname, lowercased.

    The surname is the most distinctive name substring. Accents are preserved so
    a name like "Mbappé" still matches case-insensitively.
    """
    return name.split()[-1].lower()


def flatten_player_candidate(row: dict[str, Any]) -> dict[str, Any]:
    """Flatten one row of a PlayerElo player-search response.

    Args:
        row: One raw candidate row from ``GET /v1/players``.

    Returns:
        A flat dict with keys ``id``, ``name``, ``team`` and ``league``.

    Raises:
        ValidationError: If ``row`` is not a mapping.
    """
    if not isinstance(row, dict):
        raise ValidationError(
            f"player search row: expected an object, got {type(row).__name__}"
        )
    return {
        "id": row.get("player_id"),
        "name": row.get("player_name"),
        "team": row.get("current_team"),
        "league": row.get("current_league"),
    }


def extract_player_candidates(payload: Any) -> list[dict[str, Any]]:
    """Return flattened candidate rows from a player search response.

    Args:
        payload: The parsed JSON body of ``GET /v1/players``.

    Returns:
        A list of flattened candidate dicts.

    Raises:
        ValidationError: If ``payload`` is not a list.
    """
    if not isinstance(payload, list):
        raise ValidationError(
            f"field 'players': expected a list, got {type(payload).__name__}"
        )
    return [flatten_player_candidate(row) for row in payload]


def candidate_is_verified(
    candidate: dict[str, Any], scorer_name: str, expected_team_name: str
) -> bool:
    """Return whether a PlayerElo candidate passes the identity gates.

    A candidate is verified when it is in La Liga, plays for the mapped club
    (the seed's PlayerElo club name), and shares the scorer's surname.

    Args:
        candidate: Flattened player-search candidate.
        scorer_name: Player name from football-data.org.
        expected_team_name: Mapped PlayerElo club name from the seed.

    Returns:
        True when all three gates pass.
    """
    league = normalize_name(candidate.get("league"))
    team = normalize_name(candidate.get("team"))
    expected_team = normalize_name(expected_team_name)
    return (
        league == normalize_name(LA_LIGA_LEAGUE_NAME)
        and team == expected_team
        and surname_token(candidate.get("name")) == surname_token(scorer_name)
    )


def verified_candidates(
    scorer_name: str,
    candidates: list[dict[str, Any]],
    expected_team_name: str,
) -> list[dict[str, Any]]:
    """Return candidates that pass the identity gates.

    Args:
        scorer_name: Player name from football-data.org.
        candidates: Flattened rows from the player-search response.
        expected_team_name: Mapped PlayerElo club name from the seed.

    Returns:
        Candidates that are in La Liga, at the mapped club, with the surname.
    """
    return [
        candidate
        for candidate in candidates
        if candidate_is_verified(candidate, scorer_name, expected_team_name)
    ]


def resolve_player(
    scorer: dict[str, Any],
    candidates: list[dict[str, Any]],
    expected_team_name: str | None,
) -> dict[str, Any] | None:
    """Return the one verified PlayerElo candidate for a scorer, or ``None``.

    Ambiguous matches are skipped: if more than one candidate passes the gates,
    only a unique exact full-name match is accepted.

    Args:
        scorer: Scorer dict with at least ``name``.
        candidates: Flattened rows from the player-search response.
        expected_team_name: Mapped PlayerElo club name from the seed.

    Returns:
        The verified candidate, or ``None`` when no unique match exists.
    """
    if not normalize_name(expected_team_name):
        return None
    matches = verified_candidates(
        scorer.get("name", ""), candidates, expected_team_name
    )
    if len(matches) == 1:
        return matches[0]
    if not matches:
        return None
    full_name = normalize_name(scorer.get("name"))
    exact_matches = [
        candidate
        for candidate in matches
        if normalize_name(candidate.get("name")) == full_name
    ]
    if len(exact_matches) == 1:
        return exact_matches[0]
    return None


def resolve_team_mapping(
    team_mapping: list[dict[str, Any]], fdorg_team_id: int
) -> dict[str, Any] | None:
    """Return the unique seed row for ``fdorg_team_id``, or ``None``.

    Args:
        team_mapping: Parsed seed rows.
        fdorg_team_id: football-data.org team id to look up.

    Returns:
        The matching mapping row, or ``None`` when absent or duplicated.
    """
    matches = [
        row for row in team_mapping if row.get("fdorg_team_id") == fdorg_team_id
    ]
    if len(matches) == 1:
        return matches[0]
    return None


def parse_mapping_id(row: dict[str, Any], column: str) -> int:
    """Parse one integer team id from a raw seed row.

    Args:
        row: Raw CSV row mapping column names to strings.
        column: Name of the id column to parse.

    Returns:
        The parsed integer id.

    Raises:
        ValidationError: If the value missing or not an integer.
    """
    value = row.get(column)
    try:
        return int(value)
    except (TypeError, ValueError) as err:
        raise ValidationError(
            f"team mapping column '{column}': expected integer, got {value!r}"
        ) from err


def parse_team_mapping_row(row: dict[str, Any]) -> dict[str, Any]:
    """Validate and type one team mapping CSV row.

    Args:
        row: Raw CSV row mapping column names to strings.

    Returns:
        A mapping row with integer ids and string names.

    Raises:
        ValidationError: If required columns are missing or ids are invalid.
    """
    missing = [
        column
        for column in TEAM_MAPPING_REQUIRED_COLUMNS
        if not row.get(column)
    ]
    if missing:
        raise ValidationError(
            f"team mapping row {row}: missing required columns {missing}"
        )
    return {
        "fdorg_team_id": parse_mapping_id(row, "fdorg_team_id"),
        "playerelo_team_id": parse_mapping_id(row, "playerelo_team_id"),
        "team_name": row["team_name"],
        "playerelo_team_name": row["playerelo_team_name"],
    }


def parse_team_mapping_rows(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Validate and type all raw team mapping CSV rows.

    Args:
        rows: Raw rows from ``csv.DictReader``.

    Returns:
        Parsed mapping rows.

    Raises:
        ValidationError: If any row is invalid.
    """
    return [parse_team_mapping_row(row) for row in rows]


def extract_radar(style: dict[str, Any] | None) -> dict[str, float | None]:
    """Return the style radar's six axes as a name -> value mapping.

    The ``style`` payload carries ``radar.stats`` (axis names) and ``radar.z``
    (the matching values). Missing axes become ``None``.

    Args:
        style: Parsed style response (or an empty mapping).

    Returns:
        A mapping from each radar axis to its value or ``None``.
    """
    radar = (style or {}).get("radar") or {}
    stats = radar.get("stats") or []
    z = radar.get("z") or []
    by_name = dict(zip(stats, z))
    return {axis: by_name.get(axis) for axis in RADAR_AXES}


def flatten_style(style: dict[str, Any] | None) -> dict[str, Any]:
    """Flatten a PlayerElo style response into raw-table columns.

    Args:
        style: Parsed style response (or an empty mapping).

    Returns:
        A dict of style label, position code and six radar values.
    """
    radar = extract_radar(style)
    return {
        "style_label": (style or {}).get("label"),
        "style_pos": (style or {}).get("pos"),
        "style_possession": radar["Possession"],
        "style_chance_creation": radar["Chance Creation"],
        "style_attacking": radar["Attacking"],
        "style_dribbling": radar["Dribbling"],
        "style_pressing_duels": radar["Pressing & Duels"],
        "style_discipline": radar["Discipline"],
    }


def flatten_player(
    scorer: dict[str, Any],
    found: dict[str, Any],
    value: dict[str, Any] | None,
    style: dict[str, Any] | None,
) -> dict[str, Any]:
    """Flatten one football-data.org scorer's PlayerElo enrichment row.

    Args:
        scorer: Scorer row from the football-data.org raw table.
        found: Verified PlayerElo player-search candidate.
        value: Parsed PlayerElo value response.
        style: Parsed PlayerElo style response.

    Returns:
        A flat dict matching the raw ``playerelo_players`` columns.
    """
    return {
        "fdorg_player_id": scorer.get("player_id"),
        "fdorg_team_id": scorer.get("team_id"),
        "fdorg_player_name": scorer.get("name"),
        "fdorg_team_name": scorer.get("team"),
        "goals": scorer.get("goals"),
        "playerelo_player_id": found.get("id"),
        "playerelo_player_name": found.get("name"),
        "playerelo_team": found.get("team"),
        "playerelo_league": found.get("league"),
        "elo": (value or {}).get("elo"),
        "estimated_value": (value or {}).get("estimated_value"),
        "age": (value or {}).get("age"),
        "position": (value or {}).get("position"),
        **flatten_style(style),
    }


def validate_club_response(mapping_row: dict[str, Any], club: Any) -> None:
    """Validate the identity of a PlayerElo club detail response.

    Args:
        mapping_row: The seed row whose PlayerElo id was requested.
        club: Parsed JSON response from ``GET /v1/clubs/{id}``.

    Raises:
        ValidationError: If the response is malformed or has another team id.
    """
    expected_team_id = mapping_row.get("playerelo_team_id")
    if not isinstance(club, dict):
        raise ValidationError(
            f"club response for playerelo team {expected_team_id}: "
            f"expected an object, got {type(club).__name__}"
        )
    actual_team_id = club.get("team_id")
    if actual_team_id != expected_team_id:
        raise ValidationError(
            f"club response for playerelo team {expected_team_id}: "
            f"expected team_id {expected_team_id}, got {actual_team_id!r}"
        )


def flatten_club(mapping_row: dict[str, Any], club: Any) -> dict[str, Any]:
    """Flatten one PlayerElo club detail response for the raw table.

    Args:
        mapping_row: The seed row used to request the club.
        club: Parsed JSON response from ``GET /v1/clubs/{id}``.

    Returns:
        A flat dict matching the raw ``playerelo_clubs`` columns.

    Raises:
        ValidationError: If the response identity does not match the request.
    """
    validate_club_response(mapping_row, club)
    return {
        "playerelo_team_id": mapping_row["playerelo_team_id"],
        "playerelo_club_name": club.get("name"),
        "team_elo": club.get("team_elo"),
        "league_name": club.get("league_name"),
        "last_played": club.get("last_played"),
    }


def extract_opportunities(payload: Any) -> list[dict[str, Any]]:
    """Return the club shortlist from an opportunities response.

    Args:
        payload: Parsed JSON response from ``/v1/players/{id}/opportunities``.

    Returns:
        The list of destination-club dicts.

    Raises:
        ValidationError: If ``payload["clubs"]`` is not a list.
    """
    clubs = (payload or {}).get("clubs")
    if not isinstance(clubs, list):
        raise ValidationError(
            f"field 'clubs': expected a list, got {type(clubs).__name__}"
        )
    return clubs


def flatten_factor(
    factor_name: str, factor: dict[str, Any] | None
) -> dict[str, Any]:
    """Flatten one opportunity-factor breakdown entry.

    Args:
        factor_name: Factor key from the PlayerElo breakdown (e.g. ``style``).
        factor: Factor dict with ``weight``, ``value`` and ``contribution``.

    Returns:
        Three flat columns named ``<factor>_<metric>``; missing fields are null.
    """
    factor_values = factor or {}
    return {
        f"{factor_name}_{metric}": factor_values.get(metric)
        for metric in FACTOR_METRICS
    }


def flatten_breakdown(breakdown: dict[str, Any] | None) -> dict[str, Any]:
    """Flatten every opportunity-factor breakdown entry into flat columns.

    Args:
        breakdown: The opportunity ``breakdown`` mapping, or ``None``.

    Returns:
        A flat mapping of ``<factor>_<metric>`` columns for every known factor.
    """
    breakdown_values = breakdown or {}
    factor_items = (
        flatten_factor(factor_name, breakdown_values.get(factor_name)).items()
        for factor_name in OPPORTUNITY_FACTORS
    )
    return dict(chain.from_iterable(factor_items))


def flatten_opportunity_identity(
    found: dict[str, Any], scorer: dict[str, Any], club: dict[str, Any]
) -> dict[str, Any]:
    """Flatten the player and destination-club identity fields of an opportunity.

    Args:
        found: Verified PlayerElo player-search candidate.
        scorer: Scorer row from the football-data.org raw table.
        club: One destination-club dict from the opportunities response.

    Returns:
        Flat identity and destination-key columns.
    """
    return {
        "fdorg_player_id": scorer.get("player_id"),
        "playerelo_player_id": found.get("id"),
        "playerelo_player_name": found.get("name"),
        "fdorg_player_name": scorer.get("name"),
        "rank": club.get("rank"),
        "playerelo_team_id": club.get("team_id"),
        "club_name": club.get("club_name"),
    }


def flatten_opportunity_assessment(club: dict[str, Any]) -> dict[str, Any]:
    """Flatten the scoring, flags, and reasons of one opportunity.

    Args:
        club: One destination-club dict from the opportunities response.

    Returns:
        Flat assessment and classification columns.
    """
    reasons = club.get("reasons") or []
    return {
        "score": club.get("score"),
        "fit_score": club.get("fit_score"),
        "affordability": club.get("affordability"),
        "capacity": club.get("capacity"),
        "affordability_label": club.get("affordability_label"),
        "classification": club.get("classification"),
        "open_slot": club.get("open_slot"),
        "weak_starter": club.get("weak_starter"),
        "role_label": club.get("role_label"),
        "reason": reasons[0] if reasons else None,
        "reasons": "; ".join(reasons) if reasons else None,
        "step": club.get("step"),
        "band": club.get("band"),
    }


def extract_opportunity_player(player: dict[str, Any]) -> dict[str, Any]:
    """Flatten the player block of an opportunities response.

    Args:
        player: The ``player`` object from the opportunities payload.

    Returns:
        Flat opportunity-player context columns; missing fields are null.
    """
    return {
        "opportunity_player_age": player.get("age"),
        "opportunity_player_position": player.get("position"),
        "opportunity_player_current_club": player.get("current_club"),
        "opportunity_player_current_club_id": player.get("current_club_id"),
        "opportunity_player_elo": player.get("elo"),
        "opportunity_player_value": player.get("value"),
        "opportunity_player_estimated_value": player.get("estimated_value"),
        "opportunity_player_league": player.get("league"),
    }


def extract_opportunity_meta(meta: dict[str, Any]) -> dict[str, Any]:
    """Flatten the meta block of an opportunities response.

    Args:
        meta: The ``meta`` object from the opportunities payload.

    Returns:
        Flat opportunity-meta columns; missing fields are null.
    """
    return {
        "meta_n_clubs": meta.get("n_clubs"),
        "meta_generated_label": meta.get("generated_label"),
        "meta_knob": meta.get("knob"),
        "meta_knob_label": meta.get("knob_label"),
    }


def extract_opportunity_context(payload: Any) -> dict[str, Any]:
    """Return player, meta, and disclaimer context from an opportunities response.

    Args:
        payload: Parsed JSON response from ``/v1/players/{id}/opportunities``.

    Returns:
        Flat context columns repeated on each destination-club row.

    Raises:
        ValidationError: If ``payload`` is not an object.
    """
    if not isinstance(payload, dict):
        raise ValidationError(
            f"opportunity response: expected an object, got {type(payload).__name__}"
        )
    return {
        **extract_opportunity_player(payload.get("player") or {}),
        **extract_opportunity_meta(payload.get("meta") or {}),
        "disclaimer": payload.get("disclaimer"),
    }


def flatten_opportunity(
    found: dict[str, Any],
    scorer: dict[str, Any],
    club: dict[str, Any],
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Flatten one destination club from an opportunities shortlist.

    Args:
        found: Verified PlayerElo player-search candidate.
        scorer: Scorer row from the football-data.org raw table.
        club: One destination-club dict from the opportunities response.
        context: Player/meta/disclaimer context from the opportunities payload.

    Returns:
        A flat dict for the nested raw ``clubs`` child table.
    """
    return {
        **flatten_opportunity_identity(found, scorer, club),
        **flatten_opportunity_assessment(club),
        **flatten_breakdown(club.get("breakdown")),
        **(context or {}),
    }
