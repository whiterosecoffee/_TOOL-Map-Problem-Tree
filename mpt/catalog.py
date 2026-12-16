"""Discover registered commands and follow suggested workflow steps."""
from . import __version__, tree
from .model import Graph, MptError
from .span import span


# Each relationship is recorded once, in workflow order.
STEPS = {
    "init": ("add", "import"),
    "add": ("link", "move", "delete", "undo"),
    "link": ("span", "why", "undo"),
    "import": ("span", "export", "undo"),
    "span": ("info", "count-spans", "swap-edge", "walk", "render", "undo"),
    "swap-edge": ("distance", "render", "undo"),
    "move": ("reroot", "undo"),
    "delete": ("undo",),
    "walk": ("axis", "reroot"),
    "axis": ("distance", "lca"),
    "reroot": ("lca", "render", "export"),
    "why": ("so-what", "walk"),
    "catalog": ("walk", "render"),
}


def discover(parsers, query="", depth=0):
    """Return one record per match or neighbor, with stable command IDs."""
    records = {}
    for name, (parser, writes_graph) in parsers.items():
        records[name] = {
            "summary": parser.description,
            "usage": " ".join(parser.format_usage().split()[1:]),
            "writes_graph": writes_graph,
            "next": list(STEPS.get(name, ())),
        }
    query = query.strip().casefold()
    if query in records:
        matches = [query]
    else:
        matches = [name for name, row in records.items()
                   if all(word in (row["summary"] + " " + row["usage"]).casefold()
                          for word in query.split())]
    if not matches:
        raise MptError(f"no command matches {query!r}")

    distance = dict.fromkeys(matches, 0)
    if depth:
        neighbors = {name: [] for name in records}
        for name, row in records.items():
            for target in row["next"]:
                neighbors[name].append(target)
                neighbors[target].append(name)
        frontier = matches
        for hops in range(1, depth + 1):
            frontier = {other for name in frontier for other in neighbors[name]
                        if other not in distance}
            distance.update(dict.fromkeys(frontier, hops))
            if not frontier:
                break
    selected = {name: dict(records[name], distance=distance[name])
                for name in sorted(distance, key=lambda n: (distance[n], n))}
    return {"schema": "mpt.catalog.v1", "version": __version__, "commands": selected}


def as_graph(commands):
    """Project workflow links onto a simple graph for the existing tree tools."""
    g = Graph()
    for name, row in commands.items():
        g.add_node(name, name + " — " + row["summary"], "command")
    for name, row in commands.items():
        for target in row["next"]:
            if target in commands:
                g.add_edge(name, target)
    span(g, root="catalog" if "catalog" in commands else None)
    return {"nodes": g.nodes, "edges": g.edges, "undo": []}
