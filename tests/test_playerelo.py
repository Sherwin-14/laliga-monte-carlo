"""Tests for the pure PlayerElo parsing and resolution helpers.

No API is called: every case is built from inline dicts or a temp CSV.
"""

from pathlib import Path

import pytest

from laliga_ingest.exceptions import ValidationError
from laliga_ingest.extractors.playerelo import read_team_mapping
from laliga_ingest.normalize.playerelo import (
    candidate_is_verified,
    derive_search_token,
    extract_opportunities,
    extract_opportunity_context,
    extract_opportunity_meta,
    extract_opportunity_player,
    extract_player_candidates,
    extract_radar,
    flatten_breakdown,
    flatten_club,
    flatten_factor,
    flatten_opportunity,
    flatten_player,
    flatten_player_candidate,
    normalize_name,
    parse_mapping_id,
    parse_team_mapping_row,
    parse_team_mapping_rows,
    resolve_player,
    resolve_team_mapping,
    surname_token,
)


def _scorer(**overrides: object) -> dict:
    base: dict = {
        "player_id": 42,
        "team_id": 81,
        "name": "Raphinha",
        "team": "FC Barcelona",
        "goals": 19,
    }
    base.update(overrides)
    return base


def _found(**overrides: object) -> dict:
    base: dict = {
        "id": "1496",
        "name": "Raphinha",
        "team": "Barcelona",
        "league": "La Liga",
    }
    base.update(overrides)
    return base


def _value(**overrides: object) -> dict:
    base: dict = {
        "elo": 2716.4,
        "estimated_value": 49007263,
        "age": 29,
        "position": "Midfielder",
    }
    base.update(overrides)
    return base


def _style(**overrides: object) -> dict:
    base: dict = {
        "label": "creator",
        "pos": "MID",
        "radar": {
            "stats": [
                "Possession",
                "Chance Creation",
                "Attacking",
                "Dribbling",
                "Pressing & Duels",
                "Discipline",
            ],
            "z": [0.6223, 1.1265, 1.6516, 1.6301, 0.4916, 0.3293],
        },
    }
    base.update(overrides)
    return base


def _club(**overrides: object) -> dict:
    base: dict = {
        "rank": 1,
        "team_id": 85,
        "club_name": "Paris Saint Germain",
        "score": 82.1,
        "fit_score": 82.1,
        "affordability": 1.0,
        "capacity": 123000000.0,
        "affordability_label": None,
        "classification": "upgrade",
        "reasons": ["upgrades the starter (+241 Elo)"],
        "open_slot": False,
        "weak_starter": False,
        "role_label": "basis",
        "breakdown": {
            "success_fit": {"weight": 0.28, "value": 0.9, "contribution": 19.9},
            "level_fit": {"weight": 0.12, "value": 0.08, "contribution": 0.8},
            "gap": {"weight": 0.13, "value": 0.33, "contribution": 3.3},
            "role_fit": {"weight": 0.3, "value": 1.0, "contribution": 23.1},
            "playing_time": {"weight": 0.35, "value": 1.0, "contribution": 26.9},
            "style": {"weight": 0.12, "value": 0.88, "contribution": 8.2},
        },
        "step": -228.4,
        "band": "stap_omhoog",
    }
    base.update(overrides)
    return base


def _mapping(**overrides: object) -> dict:
    base: dict = {
        "fdorg_team_id": 81,
        "playerelo_team_id": 529,
        "team_name": "FC Barcelona",
        "playerelo_team_name": "Barcelona",
    }
    base.update(overrides)
    return base


def test_derive_search_token_uses_surname() -> None:
    assert derive_search_token("Kylian Mbappé") == "mbappé"


def test_derive_search_token_single_name() -> None:
    assert derive_search_token("Raphinha") == "raphinha"


def test_normalize_name_strips_accents_and_punctuation() -> None:
    assert normalize_name("Kylian Mbappé") == "kylian mbappe"
    assert normalize_name("  RCD Espanyol de Barcelona ") == "rcd espanyol de barcelona"
    assert normalize_name("J. Bellingham") == "j bellingham"
    assert normalize_name(None) == ""


def test_surname_token_returns_last_normalized_token() -> None:
    assert surname_token("Yassir Zabiri") == "zabiri"
    assert surname_token("M. Zabiri") == "zabiri"
    assert surname_token("") == ""


def test_flatten_player_candidate_returns_first_row_fields() -> None:
    payload = [
        {
            "player_id": "1496",
            "player_name": "Raphinha",
            "current_team": "Barcelona",
        }
    ]
    assert flatten_player_candidate(payload[0]) == {
        "id": "1496",
        "name": "Raphinha",
        "team": "Barcelona",
        "league": None,
    }


def test_flatten_player_candidate_non_mapping_raises() -> None:
    with pytest.raises(ValidationError):
        flatten_player_candidate("not-a-row")


def test_extract_player_candidates_returns_flattened_rows() -> None:
    payload = [
        {
            "player_id": "1496",
            "player_name": "Raphinha",
            "current_team": "Barcelona",
            "current_league": "La Liga",
        }
    ]
    assert extract_player_candidates(payload) == [_found()]


def test_extract_player_candidates_empty_list_returns_empty() -> None:
    assert extract_player_candidates([]) == []


def test_extract_player_candidates_non_list_raises() -> None:
    with pytest.raises(ValidationError):
        extract_player_candidates({"count": 0})


def test_candidate_is_verified_passes_all_gates() -> None:
    assert candidate_is_verified(_found(), "Raphinha", "Barcelona")


def test_candidate_is_verified_rejects_wrong_team() -> None:
    found = _found(team="Real Madrid")
    assert not candidate_is_verified(found, "Raphinha", "Barcelona")


def test_candidate_is_verified_rejects_wrong_league() -> None:
    found = _found(league="Premier League")
    assert not candidate_is_verified(found, "Raphinha", "Barcelona")


def test_candidate_is_verified_rejects_wrong_surname() -> None:
    found = _found(name="Other Player")
    assert not candidate_is_verified(found, "Raphinha", "Barcelona")


def test_candidate_is_verified_ignores_accents_and_initials() -> None:
    candidate = {
        "id": "457101",
        "name": "M. Zabiri",
        "team": "Racing Santander",
        "league": "La Liga",
    }
    assert candidate_is_verified(candidate, "Yassir Zabiri", "Racing Santander")


def test_resolve_player_returns_unique_verified_candidate() -> None:
    candidate = _found()
    assert resolve_player(_scorer(), [candidate], "Barcelona") == candidate


def test_resolve_player_returns_none_without_candidates() -> None:
    assert resolve_player(_scorer(), [], "Barcelona") is None


def test_resolve_player_returns_none_when_team_mismatches() -> None:
    assert resolve_player(_scorer(), [_found(team="Real Madrid")], "Barcelona") is None


def test_resolve_player_returns_none_when_mapping_team_missing() -> None:
    assert resolve_player(_scorer(), [_found()], None) is None


def test_resolve_player_prefers_unique_exact_full_name_on_ambiguity() -> None:
    john = _found(id="1", name="John Smith", team="Barcelona")
    initial = _found(id="2", name="J. Smith", team="Barcelona")
    scorer = _scorer(name="John Smith")
    assert resolve_player(scorer, [initial, john], "Barcelona") == john


def test_resolve_player_skips_ambiguous_surname_matches() -> None:
    john = _found(id="1", name="John Smith", team="Barcelona")
    james = _found(id="2", name="James Smith", team="Barcelona")
    scorer = _scorer(name="J. Smith")
    assert resolve_player(scorer, [john, james], "Barcelona") is None


def test_resolve_team_mapping_finds_row_by_fdorg_id() -> None:
    mapping = _mapping()
    assert resolve_team_mapping([mapping], 81) == mapping


def test_resolve_team_mapping_missing_returns_none() -> None:
    assert resolve_team_mapping([_mapping()], 999) is None


def test_resolve_team_mapping_duplicate_returns_none() -> None:
    assert resolve_team_mapping([_mapping(), _mapping()], 81) is None


def test_parse_mapping_id_returns_integer() -> None:
    assert parse_mapping_id({"team_id": "81"}, "team_id") == 81


def test_parse_mapping_id_non_integer_raises() -> None:
    with pytest.raises(ValidationError):
        parse_mapping_id({"team_id": "not-an-int"}, "team_id")


def test_parse_team_mapping_row_parses_ids_and_names() -> None:
    raw = {
        "fdorg_team_id": "81",
        "playerelo_team_id": "529",
        "team_name": "FC Barcelona",
        "playerelo_team_name": "Barcelona",
    }
    assert parse_team_mapping_row(raw) == _mapping()


def test_parse_team_mapping_row_missing_column_raises() -> None:
    raw = {"fdorg_team_id": "81", "playerelo_team_id": "529"}
    with pytest.raises(ValidationError):
        parse_team_mapping_row(raw)


def test_parse_team_mapping_rows_validates_every_row() -> None:
    raw = [
        {
            "fdorg_team_id": "81",
            "playerelo_team_id": "529",
            "team_name": "FC Barcelona",
            "playerelo_team_name": "Barcelona",
        }
    ]
    assert parse_team_mapping_rows(raw) == [_mapping()]


def test_read_team_mapping_loads_typed_rows(tmp_path: Path) -> None:
    seed = tmp_path / "seed.csv"
    seed.write_text(
        "fdorg_team_id,playerelo_team_id,team_name,playerelo_team_name\n"
        "81,529,FC Barcelona,Barcelona\n",
        encoding="utf-8",
    )
    assert read_team_mapping(str(seed)) == [_mapping()]


def test_extract_radar_maps_axes_by_name() -> None:
    radar = extract_radar(_style())
    assert radar["Possession"] == 0.6223
    assert radar["Chance Creation"] == 1.1265
    assert radar["Discipline"] == 0.3293


def test_extract_radar_missing_axis_is_none() -> None:
    style = _style()
    style["radar"]["stats"] = ["Possession"]
    style["radar"]["z"] = [0.5]
    radar = extract_radar(style)
    assert radar["Possession"] == 0.5
    assert radar["Attacking"] is None


def test_extract_radar_missing_radar_returns_all_none() -> None:
    radar = extract_radar({"label": "creator"})
    assert all(v is None for v in radar.values())


def test_flatten_player_maps_fields() -> None:
    row = flatten_player(_scorer(), _found(), _value(), _style())
    assert row["fdorg_player_id"] == 42
    assert row["fdorg_team_id"] == 81
    assert row["fdorg_player_name"] == "Raphinha"
    assert row["fdorg_team_name"] == "FC Barcelona"
    assert row["goals"] == 19
    assert row["playerelo_player_id"] == "1496"
    assert row["playerelo_player_name"] == "Raphinha"
    assert row["playerelo_team"] == "Barcelona"
    assert row["elo"] == 2716.4
    assert row["estimated_value"] == 49007263
    assert row["style_label"] == "creator"
    assert row["style_dribbling"] == 1.6301


def test_flatten_player_missing_value_and_style_fill_none() -> None:
    row = flatten_player(_scorer(), _found(), {}, {})
    assert row["elo"] is None
    assert row["estimated_value"] is None
    assert row["style_label"] is None
    assert row["style_possession"] is None


def test_flatten_club_maps_fields() -> None:
    club = {
        "team_id": 529,
        "name": "Barcelona",
        "team_elo": 2647,
        "league_name": "La Liga",
        "last_played": "2026-12-02",
    }
    assert flatten_club(_mapping(), club) == {
        "playerelo_team_id": 529,
        "playerelo_club_name": "Barcelona",
        "team_elo": 2647,
        "league_name": "La Liga",
        "last_played": "2026-12-02",
    }


def test_flatten_club_missing_fields_fill_none() -> None:
    row = flatten_club(_mapping(), {"team_id": 529})
    assert row["team_elo"] is None
    assert row["playerelo_club_name"] is None


def test_flatten_club_mismatched_team_id_raises() -> None:
    with pytest.raises(ValidationError):
        flatten_club(_mapping(), {"team_id": 999, "team_elo": 2647})


def test_flatten_club_non_mapping_raises() -> None:
    with pytest.raises(ValidationError):
        flatten_club(_mapping(), [])


def test_extract_opportunities_returns_clubs() -> None:
    clubs = extract_opportunities({"clubs": [_club()]})
    assert len(clubs) == 1
    assert clubs[0]["club_name"] == "Paris Saint Germain"


def test_extract_opportunities_missing_clubs_raises() -> None:
    with pytest.raises(ValidationError):
        extract_opportunities({"count": 0})


def test_flatten_factor_maps_weight_value_contribution() -> None:
    factor = {"weight": 0.28, "value": 0.9, "contribution": 19.9}
    assert flatten_factor("success_fit", factor) == {
        "success_fit_weight": 0.28,
        "success_fit_value": 0.9,
        "success_fit_contribution": 19.9,
    }


def test_flatten_factor_missing_factor_fills_none() -> None:
    assert flatten_factor("style", None) == {
        "style_weight": None,
        "style_value": None,
        "style_contribution": None,
    }


def test_flatten_breakdown_flattens_all_known_factors() -> None:
    row = flatten_breakdown(_club()["breakdown"])
    assert row["success_fit_contribution"] == 19.9
    assert row["playing_time_weight"] == 0.35
    assert row["style_value"] == 0.88
    assert row["gap_contribution"] == 3.3


def test_flatten_breakdown_missing_breakdown_fills_all_none() -> None:
    row = flatten_breakdown(None)
    assert len(row) == 18
    assert all(value is None for value in row.values())


def test_flatten_opportunity_maps_fields() -> None:
    row = flatten_opportunity(_found(), _scorer(), _club())
    assert row["fdorg_player_id"] == 42
    assert row["playerelo_player_id"] == "1496"
    assert row["playerelo_team_id"] == 85
    assert row["club_name"] == "Paris Saint Germain"
    assert row["score"] == 82.1
    assert row["fit_score"] == 82.1
    assert row["affordability"] == 1.0
    assert row["capacity"] == 123000000.0
    assert row["affordability_label"] is None
    assert row["classification"] == "upgrade"
    assert row["open_slot"] is False
    assert row["weak_starter"] is False
    assert row["role_label"] == "basis"
    assert row["band"] == "stap_omhoog"
    assert row["step"] == -228.4
    assert row["success_fit_contribution"] == 19.9
    assert row["level_fit_weight"] == 0.12
    assert row["role_fit_value"] == 1.0


def test_flatten_opportunity_uses_first_reason_and_keeps_all_reasons() -> None:
    row = flatten_opportunity(
        _found(),
        _scorer(),
        _club(reasons=["upgrades the starter (+241 Elo)", "deep here"]),
    )
    assert row["reason"] == "upgrades the starter (+241 Elo)"
    assert row["reasons"] == "upgrades the starter (+241 Elo); deep here"


def test_flatten_opportunity_empty_reasons_is_none() -> None:
    row = flatten_opportunity(_found(), _scorer(), _club(reasons=[]))
    assert row["reason"] is None
    assert row["reasons"] is None


def test_flatten_opportunity_missing_breakdown_fills_factor_fields_none() -> None:
    club = _club()
    del club["breakdown"]
    row = flatten_opportunity(_found(), _scorer(), club)
    assert row["success_fit_weight"] is None
    assert row["style_contribution"] is None


def _opportunity_payload() -> dict:
    return {
        "player": {
            "id": "1496",
            "name": "Raphinha",
            "age": 29,
            "position": "Midfielder",
            "current_club": "Barcelona",
            "current_club_id": 529,
            "elo": 2716.4,
            "value": 49007263,
            "estimated_value": 49007263,
            "league": "La Liga",
        },
        "clubs": [_club()],
        "disclaimer": "A data-grounded shortlist.",
        "meta": {
            "n_clubs": 25,
            "generated_label": "2026-12-04",
            "knob": "zijwaarts",
            "knob_label": "Zijwaarts / direct basisspeler",
        },
    }


def test_extract_opportunity_context_maps_player_meta_and_disclaimer() -> None:
    context = extract_opportunity_context(_opportunity_payload())
    assert context["opportunity_player_age"] == 29
    assert context["opportunity_player_position"] == "Midfielder"
    assert context["opportunity_player_current_club"] == "Barcelona"
    assert context["opportunity_player_current_club_id"] == 529
    assert context["opportunity_player_elo"] == 2716.4
    assert context["opportunity_player_value"] == 49007263
    assert context["opportunity_player_estimated_value"] == 49007263
    assert context["opportunity_player_league"] == "La Liga"
    assert context["meta_n_clubs"] == 25
    assert context["meta_generated_label"] == "2026-12-04"
    assert context["meta_knob"] == "zijwaarts"
    assert context["meta_knob_label"] == "Zijwaarts / direct basisspeler"
    assert context["disclaimer"] == "A data-grounded shortlist."


def test_extract_opportunity_player_maps_fields() -> None:
    player = {
        "age": 29,
        "position": "Midfielder",
        "current_club": "Barcelona",
        "current_club_id": 529,
        "elo": 2716.4,
        "value": 49007263,
        "estimated_value": 49007263,
        "league": "La Liga",
    }
    row = extract_opportunity_player(player)
    assert row["opportunity_player_age"] == 29
    assert row["opportunity_player_elo"] == 2716.4
    assert row["opportunity_player_current_club_id"] == 529


def test_extract_opportunity_meta_maps_fields() -> None:
    meta = {
        "n_clubs": 25,
        "generated_label": "2026-12-04",
        "knob": "zijwaarts",
        "knob_label": "Zijwaarts / direct basisspeler",
    }
    row = extract_opportunity_meta(meta)
    assert row["meta_n_clubs"] == 25
    assert row["meta_knob"] == "zijwaarts"
    assert row["meta_generated_label"] == "2026-12-04"


def test_extract_opportunity_context_missing_context_fills_none() -> None:
    context = extract_opportunity_context({})
    assert all(value is None for value in context.values())


def test_extract_opportunity_context_non_mapping_raises() -> None:
    with pytest.raises(ValidationError):
        extract_opportunity_context([])


def test_flatten_opportunity_includes_response_context() -> None:
    context = extract_opportunity_context(_opportunity_payload())
    row = flatten_opportunity(_found(), _scorer(), _club(), context)
    assert row["opportunity_player_elo"] == 2716.4
    assert row["meta_n_clubs"] == 25
    assert row["meta_knob"] == "zijwaarts"
    assert row["disclaimer"] == "A data-grounded shortlist."
