"""Spanning-tree construction: mark a spanning forest on the graph's edges."""
from collections import deque
from math import prod

from . import tree
from .model import MptError

ALGOS = ("bfs", "dfs", "mst")


def _component_count(nodes, adj):
    """Kirchhoff cofactor with exact Bareiss elimination, as in fst_tool."""
    if sum(len(adj[n]) for n in nodes) == 2 * (len(nodes) - 1):
        return 1
    # Delete one row and column. Degrees still include the omitted node.
    index = {node: i for i, node in enumerate(nodes[1:])}
    size = len(index)
    matrix = [[0] * size for _ in range(size)]
    for node, i in index.items():
        matrix[i][i] = len(adj[node])
        for other in adj[node]:
            if other in index:
                matrix[i][index[other]] -= 1

    # A connected component's reduced Laplacian has positive pivots.
    previous = 1
    for k in range(size - 1):
        pivot = matrix[k][k]
        for i in range(k + 1, size):
            for j in range(k + 1, size):
                numerator = pivot * matrix[i][j] - matrix[i][k] * matrix[k][j]
                matrix[i][j] = numerator // previous
        previous = pivot
    return matrix[-1][-1]


def count_spans(g):
    """Count undirected spanning trees and component-wise forests on all edges."""
    adj = tree.adjacency(g.nodes, g.edges)
    counts = [{"nodes": nodes, "count": _component_count(nodes, adj)}
              for nodes in tree.components(adj)]
    return {
        "components": counts,
        "tree_count": counts[0]["count"] if len(counts) == 1 else 0,
        "forest_count": prod(item["count"] for item in counts),
    }


def span(g, algo="bfs", root=None, maximize=False):
    """Mark spanning-forest edges (``tree`` = True), leave the rest False.

    bfs/dfs start at ``root`` (default: first node) and cover every component.
    mst is Kruskal over edge weights as costs (``maximize`` keeps the heaviest instead).
    Returns (tree_edges, non_tree_edges, components).
    """
    if algo not in ALGOS:
        raise MptError(f"unknown algorithm: {algo} (choose from {', '.join(ALGOS)})")
    if not g.nodes:
        raise MptError("graph is empty")
    if root is not None:
        g.require(root)

    adj = {n: [] for n in g.nodes}
    for i, e in enumerate(g.edges):
        adj[e["src"]].append((e["dst"], i))
        adj[e["dst"]].append((e["src"], i))

    chosen, ncomp = set(), 0
    if algo == "mst":
        uf = {n: n for n in g.nodes}

        def find(x):
            while uf[x] != x:
                uf[x] = uf[uf[x]]
                x = uf[x]
            return x

        order = sorted(range(len(g.edges)), key=lambda i: g.edges[i]["weight"], reverse=maximize)
        for i in order:
            a, b = find(g.edges[i]["src"]), find(g.edges[i]["dst"])
            if a != b:
                uf[a] = b
                chosen.add(i)
        ncomp = len({find(n) for n in g.nodes})
    else:
        starts = ([root] if root else []) + list(g.nodes)
        seen = set()
        for s in starts:
            if s in seen:
                continue
            ncomp += 1
            if algo == "bfs":
                seen.add(s)
                q = deque([s])
                while q:
                    u = q.popleft()
                    for v, i in adj[u]:
                        if v not in seen:
                            seen.add(v)
                            chosen.add(i)
                            q.append(v)
            else:  # dfs: mark on pop so the result is a true depth-first tree
                stack = [(s, None)]
                while stack:
                    u, via = stack.pop()
                    if u in seen:
                        continue
                    seen.add(u)
                    if via is not None:
                        chosen.add(via)
                    stack.extend((v, i) for v, i in reversed(adj[u]) if v not in seen)

    for i, e in enumerate(g.edges):
        e["tree"] = i in chosen
    return len(chosen), len(g.edges) - len(chosen), ncomp
