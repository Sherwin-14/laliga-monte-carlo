"""Tests for the pure PlayerElo parsing helpers.

No API is called: every case is built from inline dicts.
"""

import pytest

from laliga_ingest.exceptions import ValidationError
from laliga_ingest.normalize.playerelo import (
    derive_search_token,
    extract_opportunities,
    extract_player_id,
    extract_radar,
    flatten_opportunity,
    flatten_player,
)


def _scorer(**overrides: object) -> dict:
    base: dict = {"name": "Raphinha", "team": "FC Barcelona", "goals": 19}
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
        "club_name": "Paris Saint Germain",
        "score": 82.1,
        "fit_score": 82.1,
        "classification": "upgrade",
        "reasons": ["upgrades the starter (+241 Elo)"],
        "step": -228.4,
    }
    base.update(overrides)
    return base


def test_derive_search_token_uses_surname() -> None:
    assert derive_search_token("Kylian Mbappé") == "mbappé"


def test_derive_search_token_single_name() -> None:
    assert derive_search_token("Raphinha") == "raphinha"


def test_extract_player_id_returns_first_row() -> None:
    payload = [
        {"player_id": "1496", "player_name": "Raphinha", "current_team": "Barcelona"}
    ]
    assert extract_player_id(payload) == {
        "id": "1496",
        "name": "Raphinha",
        "team": "Barcelona",
        "league": None,
    }


def test_extract_player_id_empty_list_returns_none() -> None:
    assert extract_player_id([]) is None


def test_extract_player_id_non_list_returns_none() -> None:
    assert extract_player_id({"count": 0}) is None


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
    assert row["player_id"] == "1496"
    assert row["player_name"] == "Raphinha"
    assert row["team_name"] == "FC Barcelona"
    assert row["goals"] == 19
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


def test_extract_opportunities_returns_clubs() -> None:
    clubs = extract_opportunities({"clubs": [_club()]})
    assert len(clubs) == 1
    assert clubs[0]["club_name"] == "Paris Saint Germain"


def test_extract_opportunities_missing_clubs_raises() -> None:
    with pytest.raises(ValidationError):
        extract_opportunities({"count": 0})


def test_flatten_opportunity_uses_first_reason() -> None:
    row = flatten_opportunity("1496", "Raphinha", _club())
    assert row["reason"] == "upgrades the starter (+241 Elo)"
    assert row["classification"] == "upgrade"


def test_flatten_opportunity_empty_reasons_is_none() -> None:
    row = flatten_opportunity("1496", "Raphinha", _club(reasons=[]))
    assert row["reason"] is None
