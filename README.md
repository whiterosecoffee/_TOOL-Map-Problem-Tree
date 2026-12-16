# Map Problem Tree (`mpt`)

Traverse and edit free (unrooted) spanning trees of problem graphs. Pure standard library, Python 3.9+. Design background: [TOOLS.md](TOOLS.md).

Edges are directed **cause -> effect**, but the tree view ignores direction, so any node can be the root. `span` marks a spanning tree on the graph; unmarked edges stay as dashed non-tree edges.

## Discover commands

Run `python -m mpt catalog` to list every registered command. Search by exact
command name or words in the description and usage. Depth expands in both
directions along suggested workflows, up to eight steps. Each command appears
once at its shortest distance. Use `mpt COMMAND --help` for option details.

```bash
python -m mpt catalog svg
python -m mpt catalog count-spans --depth 2
python -m mpt catalog --json
python -m mpt catalog --graph > commands.json
python -m mpt walk commands.json --root catalog
python -m mpt render commands.json --root catalog --to svg -o commands.svg
```

The JSON catalog uses schema `mpt.catalog.v1`. Each command ID maps to its
summary, usage, graph write flag, suggested next IDs and search distance.
Filtered records can point to IDs outside the result. Use the full catalog
for indexing. The graph export includes just the selected commands and links.
In this graph arrows mean suggested next steps. Following a link only explores
the workflow. Commands such as `render` can write an output file while reading
the input graph.

## Work with a problem graph

```bash
python -m mpt init g.json
python -m mpt import g.json outline.md          # child = cause of parent
python -m mpt add g.json c3 "Late planting" --causes drought
python -m mpt link g.json c3 poor-soil          # extra edge, may create a cycle
python -m mpt count-spans g.json --json
python -m mpt span g.json --algo mst            # bfs | dfs | mst  (--max keeps heaviest)
python -m mpt info g.json                       # counts, centre, diameter
python -m mpt walk g.json --order euler         # pre | post | level | euler
python -m mpt axis g.json c3 path-to --to low-yield
python -m mpt distance g.json c3 low-yield     # number of tree edges
python -m mpt lca g.json c3 poor-soil --root low-yield
python -m mpt reroot g.json c3                  # same tree, new root
python -m mpt why g.json low-yield              # all upstream causes (whole graph)
python -m mpt so-what g.json c3                 # all downstream effects
python -m mpt move g.json c3 --to poor-soil
python -m mpt undo g.json
python -m mpt render g.json --to mermaid        # text | mermaid | dot | svg
python -m mpt render g.json --to svg -o tree.svg
python -m mpt export g.json --to opml -o out.opml
```

Without `--root`, views are rooted at the tree's centre. Traversal commands such as walk and axis take `--json` for JSON lines. Run tests with `python -m unittest discover -s tests -t .`.

Distance counts edges along the tree path. LCA prints a node ID and depends on the selected root. Both commands require the queried nodes to share a tree component.

### Count alternatives

`count-spans` prints the exact number of undirected spanning trees, treating
each link equally across the entire graph. Direction, weight and the current
tree selection have no effect. A triangle has three choices. A disconnected
or empty graph has zero spanning trees. With `--json`, each connected component
gets its own count and `forest_count` is their product (one for an empty graph).
The method adapts the Free Spanning Trees operator's Kirchhoff cofactor and
exact integer elimination. A cyclic component of size n uses O(n²) memory and
O(n³) arithmetic operations.

### Exchange tree edges

Run `python -m mpt swap-edge g.json --in A C --out B C` to promote an
existing cross-link between A and C. The tree edge between B and C must be on
the current tree path from A to C. You can give each pair of endpoints in
either order. Both edges keep their original direction and weight.
Run `python -m mpt undo g.json` to restore the previous tree.

## v0 limits

- SVG uses an indented layout. Long links can pass behind intermediate nodes.
- Undo keeps up to 100 full snapshots inside the graph file.
- Steiner trees and query/diff are roadmap items in TOOLS.md.
