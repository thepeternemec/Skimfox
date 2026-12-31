"""The European data portal exposes metadata in several languages, with no sign-in."""

import json
from urllib.parse import parse_qs, urlsplit

import pytest

from skimfox.api import read, run
from skimfox.channels import get_channel
from skimfox.runtime import cli, state

RECORD = {
    "id": "velo-paris",
    "title": {"fr": "Réseau cyclable", "en": "Cycle network"},
    "description": {"fr": "Les axes cyclables à Paris."},
    "translation_meta": {"details": {
        "fr": {"machine_translated": False},
        "en": {"machine_translated": True, "original_language": "fr"},
    }},
    "country": {"id": "fr"},
    "catalog": {"id": "data-gouv-fr"},
    "publisher": {"name": "Ville de Paris"},
    "issued": "2025-02-01",
    "modified": "2026-03-04",
    "distributions": [
        {"format": {"id": "CSV"}, "download_url": ["https://publisher.example/large.csv"]},
        {"format": {"id": "GeoJSON"}}, {"format": {"id": "CSV"}}, {},
    ],
}


def portal(monkeypatch, result):
    calls = []

    def request(url, *, timeout, **kwargs):
        # Subtracting monotonic timestamps can add a rounding error within one clock tick.
        assert 0 < timeout <= 30 + 1e-9
        calls.append(urlsplit(url))
        return json.dumps({"result": result}).encode()

    monkeypatch.setattr("skimfox.channels.eu.http_request", request)
    return calls


def test_eu_cli_search_uses_country_facet_and_local_title(monkeypatch, capsys):
    calls = portal(monkeypatch, {"results": [RECORD, RECORD]})
    assert cli.main(["eu", "search", "vélo & train", "--country", "FR", "--lang", "fr", "--limit", "1"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["backend"] == "data.europa.eu"
    assert len(calls) == 1
    url = calls[0]
    assert (url.scheme, url.netloc, url.path) == ("https", "data.europa.eu", "/api/hub/search/search")
    params = parse_qs(url.query)
    assert params["q"] == ["vélo & train"] and params["limit"] == ["1"]
    assert params["filters"] == ["dataset"] and json.loads(params["facets"][0]) == {"country": ["fr"]}
    item, = data["items"]
    assert item["title"] == "Réseau cyclable"
    assert item["url"] == "https://data.europa.eu/data/datasets/velo-paris?locale=fr"
    assert item["author"] == "Ville de Paris" and item["published_at"] == "2025-02-01"
    assert item["raw"]["id"] == "velo-paris" and item["raw"]["country"] == "fr"
    assert item["raw"]["formats"] == ["CSV", "GeoJSON"]
    assert item["raw"]["title_machine_translated"] is False
    assert not state.exists()


def test_eu_results_report_language_fallback_and_machine_translation(monkeypatch):
    calls = portal(monkeypatch, {"results": [RECORD]})
    item = run("eu", "search", query="cycle", lang="it")["items"][0]
    assert "facets" not in parse_qs(calls[0].query)
    assert item["title"] == "Cycle network" and item["text"] == "Les axes cyclables à Paris."
    assert item["raw"]["title_language"] == "en"
    assert item["raw"]["description_language"] == "fr"
    assert item["raw"]["title_machine_translated"] is True


@pytest.mark.parametrize("target,expected", [
    ("velo-paris", "Cycle network"),
    ("https://data.europa.eu/data/datasets/velo-paris?locale=fr", "Réseau cyclable"),
    ("http://data.europa.eu/88u/dataset/velo-paris", "Cycle network"),
])
def test_eu_read_uses_only_the_portal_and_respects_link_locale(monkeypatch, target, expected):
    calls = portal(monkeypatch, RECORD)
    result = read(target) if "://" in target else run("eu", "read", target=target)
    assert result["channel"] == "eu" and result["items"][0]["title"] == expected
    assert [url.geturl() for url in calls] == ["https://data.europa.eu/api/hub/search/datasets/velo-paris"]


def test_eu_read_language_can_override_locale(monkeypatch):
    portal(monkeypatch, RECORD)
    result = run("eu", "read", target="https://data.europa.eu/data/datasets/velo-paris?locale=fr", lang="en")
    assert result["items"][0]["title"] == "Cycle network"


@pytest.mark.parametrize("target", [
    "https://data.europa.eu.example.org/data/datasets/velo-paris",
    "https://example.org@data.europa.eu/data/datasets/velo-paris",
    "https://data.europa.eu/en/news", "https://data.europa.eu/data/datasets/../catalog",
    "https://data.europa.eu/88u/dataset/%2fadmin", "..", "a/b",
])
def test_eu_only_accepts_dataset_ids_and_exact_portal_links(target):
    channel = get_channel("eu")
    assert channel is not None and not channel.can_handle(target)
    result = run("eu", "read", target=target)
    assert result["error"]["code"] == "BAD_INPUT" and result["meta"]["attempts"] == []


@pytest.mark.parametrize("kwargs", [{"country": "France"}, {"lang": "fr,en"}, {"limit": 1001}])
def test_eu_search_rejects_bad_filters_before_io(kwargs):
    result = run("eu", "search", query="train", **kwargs)
    assert result["error"]["code"] == "BAD_INPUT" and result["meta"]["attempts"] == []


def test_no_matches_succeed_without_inventing_a_record(monkeypatch):
    portal(monkeypatch, {"results": []})
    result = run("eu", "search", query="empty")
    assert result["ok"] and not result["items"]


@pytest.mark.parametrize("data", [{}, {"results": None}, {"results": [{"id": "../outside"}]}])
def test_eu_bad_upstream_response_is_not_an_empty_search(monkeypatch, data):
    portal(monkeypatch, data)
    result = run("eu", "search", query="train")
    assert result["error"]["code"] == "UPSTREAM_BROKEN"


def test_eu_action_help_and_setup_describe_metadata_only(capsys):
    from skimfox.channels import get_all_channels
    from skimfox.runtime import onboarding

    assert cli.main(["eu", "search", "--help"]) == 0
    help_text = capsys.readouterr().out
    assert "--lang" in help_text and "--country" in help_text and "data.europa.eu" in help_text
    summary = onboarding.capability_summary(get_all_channels(), [])
    entry = next(ch for ch in summary["channels"] if ch["channel"] == "eu")
    assert "data.europa.eu" in entry["public_access"]
    assert "metadata" in entry["public_access"].lower()
