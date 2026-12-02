"""Import/export (Markdown outline, OPML) and rendering (text, Mermaid, DOT, SVG).

Outline convention: a child is a *cause* of its parent, so the top item is the
focal problem and import creates edges child -> parent (cause -> effect).
"""
import re
import xml.etree.ElementTree as ET

from .model import MptError
from .tree import center, components, preorder_depth, rooted, view


def slug(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "node"


def unique_id(label, taken):
    base, nid, i = slug(label), slug(label), 2
    while nid in taken:
        nid, i = f"{base}-{i}", i + 1
    return nid


# -- import ----------------------------------------------------------------
def parse_markdown(text):
    items, base = [], 0
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m:
            depth = len(m[1]) - 1
            base = depth + 1
            items.append((depth, m[2]))
            continue
        m = re.match(r"^(\s*)[-*+]\s+(.+?)\s*$", line)
        if m:
            items.append((base + len(m[1].expandtabs(2)) // 2, m[2]))
    return items


def parse_opml(text):
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise MptError(f"invalid OPML: {e}")
    body = root.find("body")
    if body is None:
        raise MptError("invalid OPML: no <body>")
    items = []
    stack = [(o, 0) for o in reversed(list(body))]
    while stack:
        el, d = stack.pop()
        items.append((d, el.get("text") or el.get("title") or "(untitled)"))
        stack.extend((c, d + 1) for c in reversed(list(el)))
    return items


def import_items(g, items):
    """Add outline items to ``g`` as a forest; returns the number of nodes added."""
    mark = g.has_marked() or not g.edges
    stack = []
    for depth, label in items:
        nid = unique_id(label, g.nodes)
        g.add_node(nid, label)
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if stack:
            g.add_edge(nid, stack[-1][1], tree=mark)
        stack.append((depth, nid))
    return len(items)


# -- export ----------------------------------------------------------------
def export_markdown(g, v):
    lines = []
    for n, d in preorder_depth(v.children, v.root):
        lines.append(f"# {g.label(n)}" if d == 0 else f"{'  ' * (d - 1)}- {g.label(n)}")
    return "\n".join(lines) + "\n"


def export_opml(g, v):
    opml = ET.Element("opml", version="2.0")
    ET.SubElement(ET.SubElement(opml, "head"), "title").text = g.label(v.root)
    body = ET.SubElement(opml, "body")
    elems = {}
    for n, _ in preorder_depth(v.children, v.root):
        parent = body if v.parent[n] is None else elems[v.parent[n]]
        elems[n] = ET.SubElement(parent, "outline", text=g.label(n))
    ET.indent(opml)
    return ET.tostring(opml, encoding="unicode", xml_declaration=False) + "\n"


# -- render ----------------------------------------------------------------
def render_text(g, v):
    lines = [f"{'  ' * d}{g.label(n)}  [{n}]" for n, d in preorder_depth(v.children, v.root)]
    if g.has_marked():
        extra = [e for e in g.edges if not e["tree"]]
        lines += [f"~ {e['src']} -> {e['dst']}" for e in extra]
    outside = [n for n in g.nodes if n not in v.parent]
    if outside:
        lines.append(f"(not reachable from {v.root}: {', '.join(outside)})")
    return "\n".join(lines) + "\n"


def render_mermaid(g, v=None):
    ids = {n: f"n{i}" for i, n in enumerate(g.nodes)}
    lines = ["graph BT"]  # causes below, the problem they feed on top
    for n, info in g.nodes.items():
        lines.append(f'  {ids[n]}["{info["label"].replace(chr(34), "#quot;")}"]')
    marked = g.has_marked()
    for e in g.edges:
        arrow = "-->" if (e["tree"] or not marked) else "-.->"
        lines.append(f"  {ids[e['src']]} {arrow} {ids[e['dst']]}")
    return "\n".join(lines) + "\n"


def render_dot(g, v=None):
    def q(s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

    lines = ["digraph problem_tree {", "  rankdir=BT;"]
    for n, info in g.nodes.items():
        lines.append(f"  {q(n)} [label={q(info['label'])}];")
    marked = g.has_marked()
    for e in g.edges:
        style = "" if (e["tree"] or not marked) else " [style=dashed]"
        lines.append(f"  {q(e['src'])} -> {q(e['dst'])}{style};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def render_svg(g, v=None):
    """Lay out all components with the selected root in the first row."""
    if v is None:
        v = view(g)
    positions, labels = {}, {}
    row = 0
    for component in sorted(components(v.adj), key=lambda nodes: v.root not in nodes):
        if v.root in component:
            root, children = v.root, v.children
        else:
            root = center(v.adj, component)
            _, children = rooted(v.adj, root)
        for node, depth in preorder_depth(children, root):
            positions[node] = (20 + 44 * depth, 20 + 54 * row)
            # Keep labels on one line and replace characters invalid in XML 1.0.
            labels[node] = re.sub(
                r"[^\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]",
                "\uFFFD",
                " ".join(g.label(node).split()),
            )
            row += 1
        row += 1

    widths = {node: max(72, 24 + 15 * len(label)) for node, label in labels.items()}
    width = max(x + widths[node] for node, (x, _) in positions.items()) + 20
    height = max(y for _, y in positions.values()) + 54
    svg = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg",
        "viewBox": f"0 0 {width} {height}",
        "width": str(width),
        "height": str(height),
        "role": "img",
    })
    ET.SubElement(svg, "title").text = "Problem tree"
    defs = ET.SubElement(svg, "defs")
    marker = ET.SubElement(defs, "marker", id="arrow", viewBox="0 0 8 8",
                           refX="8", refY="4", markerWidth="8", markerHeight="8",
                           orient="auto")
    ET.SubElement(marker, "path", d="M0 0 L8 4 L0 8 Z", fill="#526579")

    marked = g.has_marked()
    for edge in g.edges:
        source, target = edge["src"], edge["dst"]
        sx, sy = positions[source]
        tx, ty = positions[target]
        below = sy < ty
        start_y = sy + 34 if below else sy
        end_y = ty if below else ty + 34
        attrs = {
            "x1": str(sx + 18), "y1": str(start_y),
            "x2": str(tx + 18), "y2": str(end_y),
            "stroke": "#526579", "marker-end": "url(#arrow)",
        }
        if marked and not edge["tree"]:
            attrs["stroke-dasharray"] = "5 4"
        ET.SubElement(svg, "line", attrs)

    for node, (x, y) in positions.items():
        group = ET.SubElement(svg, "g")
        ET.SubElement(group, "rect", x=str(x), y=str(y), width=str(widths[node]),
                      height="34", rx="6", stroke="#526579",
                      fill="#dbeafe" if node == v.root else "#fff")
        ET.SubElement(group, "text", x=str(x + 12), y=str(y + 22),
                      fill="#182638", attrib={"font-family": "sans-serif",
                                               "font-size": "14"}).text = labels[node]
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


RENDERERS = {"text": render_text, "mermaid": render_mermaid, "dot": render_dot, "svg": render_svg}
