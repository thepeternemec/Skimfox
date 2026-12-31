"""Search and read catalogue metadata via the public data.europa.eu Search API."""

from __future__ import annotations

import json
import re
from urllib.parse import parse_qs, urlencode

from agent_reach.runtime.result import BAD_INPUT, UPSTREAM_BROKEN, ReachError, make_item
from agent_reach.runtime.run import http_request

from .base import Action, Channel, Param

_API = "https://data.europa.eu/api/hub/search/"
_ID = r"[A-Za-z0-9_-][A-Za-z0-9_.~-]*"
_LINK = re.compile(
    rf"https?://data\.europa\.eu/(?:data/datasets|88u/dataset)/({_ID})/?(?:\?([^#]*))?(?:#.*)?",
    re.IGNORECASE | re.ASCII,
)
_CODE = re.compile("[a-zA-Z]{2}")


def _target(target: str) -> tuple[str, str]:
    if re.fullmatch(_ID, target):
        return target, "en"
    link = _LINK.fullmatch(target)
    if not link:
        raise ReachError(BAD_INPUT, "Use a dataset ID or a data.europa.eu dataset link")
    locale = parse_qs(link[2] or "").get("locale", ["en"])[0]
    return link[1], locale.lower() if _CODE.fullmatch(locale) else "en"


def _get(path: str, timeout: float) -> dict:
    response = http_request(_API + path, headers={"Accept": "application/json"}, timeout=timeout)
    payload = json.loads(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("result"), dict):
        raise ReachError(UPSTREAM_BROKEN, "Missing result from data.europa.eu")
    return payload["result"]


def _localised(values: dict | None, preferred: str) -> tuple[str | None, str | None]:
    """The portal can have a translated title but only an original description."""
    if isinstance(values, dict):
        for language in (preferred, "en", *sorted(values)):
            text = values.get(language)
            if isinstance(text, str) and text.strip():
                return text.strip(), language
    return None, None


def _item(record: dict, lang: str) -> dict:
    dataset_id = record.get("id") if isinstance(record, dict) else None
    if not isinstance(dataset_id, str) or not re.fullmatch(_ID, dataset_id):
        raise ReachError(UPSTREAM_BROKEN, "Invalid dataset ID from data.europa.eu")
    title, title_lang = _localised(record.get("title"), lang)
    description, description_lang = _localised(record.get("description"), lang)
    translations = (record.get("translation_meta") or {}).get("details") or {}
    formats = {
        fmt["id"] for dist in record.get("distributions") or []
        if isinstance(dist, dict) and isinstance(fmt := dist.get("format"), dict) and fmt.get("id")
    }
    return make_item(
        title=title,
        url=f"https://data.europa.eu/data/datasets/{dataset_id}?" + urlencode({"locale": title_lang or lang}),
        author=(record.get("publisher") or {}).get("name"),
        published_at=record.get("issued"),
        text=description,
        raw={
            "id": dataset_id,
            "country": (record.get("country") or {}).get("id"),
            "catalogue": (record.get("catalog") or {}).get("id"),
            "modified": record.get("modified"),
            "formats": sorted(formats),
            "title_language": title_lang,
            "description_language": description_lang,
            "title_machine_translated": translations.get(title_lang, {}).get("machine_translated"),
            "description_machine_translated": translations.get(description_lang, {}).get("machine_translated"),
        },
    )


class EuropeanDataChannel(Channel):
    name = "eu"
    description = "European public datasets on data.europa.eu"
    level = "default"
    actions = (
        Action(
            "search", "Find public datasets by topic and catalogue country",
            (
                Param("query", "search terms in the language of your choice"),
                Param("country", "two-letter catalogue country code, e.g. fr or at", required=False),
                Param("lang", "preferred metadata language, e.g. en, fr or de", required=False, default="en"),
                Param("limit", "maximum number of datasets (1 to 1000)", required=False, type=int, default=5),
            ),
            (("data.europa.eu", "search"),),
            live_test={"query": "pistes cyclables Paris", "country": "fr", "limit": 2},
        ),
        Action(
            "read", "Read a dataset description, publisher and available formats",
            (
                Param("target", "data.europa.eu dataset URL or ID"),
                Param("lang", "preferred language, defaults to the link locale or English", required=False),
            ),
            (("data.europa.eu", "read"),),
            live_test={"target": "97ef14eb-f280-48a7-96c0-df03859b06c2", "lang": "de"},
        ),
    )

    def can_handle(self, url: str) -> bool:
        return bool(_LINK.fullmatch(url))

    def validate_params(self, action: str, params: dict) -> None:
        for key in ("lang", "country"):
            if params.get(key) and not _CODE.fullmatch(params[key]):
                raise ReachError(BAD_INPUT, f"{key} must be a two-letter code")
        if action == "read":
            _target(params["target"])
        elif params["limit"] > 1000:
            raise ReachError(BAD_INPUT, "data.europa.eu accepts up to 1000 datasets per search")

    def search(self, *, query: str, country: str | None, lang: str, limit: int, timeout: float) -> list:
        params = {"q": query, "filters": "dataset", "limit": str(limit)}
        if country:
            params["facets"] = json.dumps({"country": [country.lower()]})
        records = _get("search?" + urlencode(params), timeout).get("results")
        if not isinstance(records, list):
            raise ReachError(UPSTREAM_BROKEN, "Missing dataset list from data.europa.eu")
        return [_item(record, lang.lower()) for record in records[:limit]]

    def read(self, *, target: str, lang: str | None, timeout: float) -> list:
        dataset_id, locale = _target(target)
        record = _get("datasets/" + dataset_id, timeout)
        return [_item(record, (lang or locale).lower())]
