import json
import os

from src.models import PressRelease


def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(path: str, state: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def is_new(state: dict, url: str) -> bool:
    return url not in state


def mark_seen(state: dict, release: PressRelease, seen_at: str) -> None:
    state[release.url] = {
        "title": release.title,
        "date": release.date,
        "seen_at": seen_at,
        "pr_url": None,
    }


def set_pr_url(state: dict, url: str, pr_url: str) -> None:
    state[url]["pr_url"] = pr_url
