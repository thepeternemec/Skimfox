"""Compatibility with the original channel return types and errors."""

from skimfox.runtime.result import (
    BAD_INPUT,
    DEFAULT_HINTS,
    FINAL_CODES,
    NEED_LOGIN,
    NEED_SETUP,
    NOT_FOUND,
    PLATFORM_BLOCKED,
    RATE_LIMITED,
    SCHEMA_VERSION,
    TIMEOUT,
    UPSTREAM_BROKEN,
    ReachError,
    classify,
    envelope,
    make_item,
    unix_to_iso,
)

__all__ = [
    "BAD_INPUT", "DEFAULT_HINTS", "FINAL_CODES", "NEED_LOGIN", "NEED_SETUP",
    "NOT_FOUND", "PLATFORM_BLOCKED", "RATE_LIMITED", "SCHEMA_VERSION", "TIMEOUT",
    "UPSTREAM_BROKEN", "ReachError", "classify", "envelope", "make_item", "unix_to_iso",
]
