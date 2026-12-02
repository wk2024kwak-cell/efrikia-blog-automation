from dataclasses import dataclass


@dataclass
class PressRelease:
    title: str
    url: str
    date: str
    excerpt: str
