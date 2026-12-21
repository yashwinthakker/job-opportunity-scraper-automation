from __future__ import annotations

from dataclasses import asdict, dataclass, field

SNIPPET_MAX = 300


@dataclass(frozen=True)
class Job:
    company: str
    title: str
    location: str
    url: str
    source: str
    ats_id: str | None = None
    posted: str | None = None
    pay: str | None = None
    snippet: str = ""

    def __post_init__(self) -> None:
        if len(self.snippet) > SNIPPET_MAX:
            object.__setattr__(self, "snippet", self.snippet[:SNIPPET_MAX])

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Job":
        fields = Job.__dataclass_fields__
        return Job(**{k: v for k, v in d.items() if k in fields})


@dataclass(frozen=True)
class NewsItem:
    title: str
    url: str
    source: str
    published: str | None = None
    note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "NewsItem":
        fields = NewsItem.__dataclass_fields__
        return NewsItem(**{k: v for k, v in d.items() if k in fields})


@dataclass
class RunHealth:
    companies_checked: int = 0
    failures: list[tuple[str, str]] = field(default_factory=list)
    emails_read: int = 0
    feeds_read: int = 0
    truncated: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "companies_checked": self.companies_checked,
            "failures": [list(f) for f in self.failures],
            "emails_read": self.emails_read,
            "feeds_read": self.feeds_read,
            "truncated": list(self.truncated),
        }

    @staticmethod
    def from_dict(d: dict) -> "RunHealth":
        return RunHealth(
            companies_checked=d.get("companies_checked", 0),
            failures=[tuple(f) for f in d.get("failures", [])],
            emails_read=d.get("emails_read", 0),
            feeds_read=d.get("feeds_read", 0),
            truncated=list(d.get("truncated", [])),
        )


@dataclass(frozen=True)
class Company:
    name: str
    careers_url: str
    track: str
    geography: str
    priority: int
    active: bool


@dataclass
class SheetConfig:
    companies: list[Company]
    roles: list[str]
    never: list[str]
    known_links: set[str]
    known_keys: set[str]


TRACKS = ("operator", "investing", "consulting", "other")
CVS = ("Kernel", "Davidson Kempner", "")


@dataclass(frozen=True)
class JudgedJob:
    job: Job
    region: str
    fit_score: int
    track: str
    cv: str
    reason: str
    pay: str
    visa_tag: str = ""

    @property
    def bucket(self) -> str:
        if self.fit_score >= 7:
            return "strong"
        if self.fit_score >= 5:
            return "possible"
        return "misfit"
