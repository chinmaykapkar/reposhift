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
class Graph:
    dependencies: dict[str, list[str]] = field(default_factory=dict)
    external: list[str] = field(default_factory=list)
    cycles: list[list[str]] = field(default_factory=list)
    order: list[str] = field(default_factory=list)


@dataclass
class Readiness:
    status: str = "blocked"
    supported_gets: int = 0
    skipped_routes: int = 0
    entry_points: list[str] = field(default_factory=list)


@dataclass
class Inventory:
    files: list[Source] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    graph: Graph = field(default_factory=Graph)
    readiness: Readiness = field(default_factory=Readiness)
