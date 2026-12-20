from dataclasses import dataclass, field


@dataclass(frozen=True)
class Route:
    path: str
    handler: str
    line: int


@dataclass
class Source:
    path: str
    imports: list[str] = field(default_factory=list)
    entries: list[str] = field(default_factory=list)
    routes: list[Route] = field(default_factory=list)


@dataclass
class Inventory:
    files: list[Source] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
