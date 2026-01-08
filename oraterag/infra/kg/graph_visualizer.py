"""Render the knowledge graph as an interactive HTML page (pyvis), like LightRAG's graph_visual_with_html.py.
"""
import html
from pathlib import Path

import networkx as nx
from pyvis.network import Network

GRAPH_FIELD_SEP = "<SEP>"

TYPE_COLORS = {
    "Person": "#e15759", "Organization": "#4e79a7", "Location": "#59a14f", "Event": "#f28e2b",
    "Concept": "#b07aa1", "Method": "#76b7b2", "Content": "#edc948", "Data": "#ff9da7",
    "Artifact": "#9c755f", "Creature": "#8cd17d", "NaturalObject": "#86bcb6", "Other": "#bab0ac",
    "UNKNOWN": "#d3d3d3",
}
FALLBACK_COLOR = "#79706e"


def select_subgraph(graph: nx.Graph, entity: str | None = None, depth: int = 2,
                    max_nodes: int = 300) -> nx.Graph:
    """Neighbourhood of `entity` up to `depth` hops, or the whole graph; capped to the best-connected nodes."""
    if entity:
        if entity not in graph:
            raise KeyError(entity)
        graph = nx.ego_graph(graph, entity, radius=depth)
    if graph.number_of_nodes() > max_nodes:
        keep = sorted(graph.nodes, key=graph.degree, reverse=True)[:max_nodes]
        if entity and entity not in keep:
            keep[-1] = entity
        graph = graph.subgraph(keep)
    return graph


def _tooltip(*lines: str) -> str:
    return "\n".join(html.unescape(line).replace(GRAPH_FIELD_SEP, "\n• ") for line in lines if line)


def render_graph_html(graph: nx.Graph, output: Path, highlight: str | None = None) -> Path:
    net = Network(height="85vh", width="100%", bgcolor="#ffffff", font_color="#222222",
                  cdn_resources="remote", select_menu=False, filter_menu=True)

    degrees = dict(graph.degree)
    for name, data in graph.nodes(data=True):
        entity_type = data.get("entity_type", "UNKNOWN")
        net.add_node(
            name,
            label=name,
            color=TYPE_COLORS.get(entity_type, FALLBACK_COLOR),
            size=12 + 4 * min(degrees.get(name, 0), 10),
            borderWidth=4 if name == highlight else 1,
            title=_tooltip(f"{name}  [{entity_type}]", data.get("description", ""),
                           f"Sources: {data.get('source_id', '').replace(GRAPH_FIELD_SEP, ', ')}"),
            entity_type=entity_type,
        )

    for source, target, data in graph.edges(data=True):
        weight = float(data.get("weight", 1.0))
        net.add_edge(
            source, target,
            width=min(1 + weight, 8),
            label=(data.get("keywords") or "").split(",")[0],
            title=_tooltip(f"{source} — {target}", f"Keywords: {data.get('keywords', '')}",
                           data.get("description", ""), f"Weight: {weight}"),
        )

    net.barnes_hut(gravity=-6000, spring_length=160)
    net.toggle_physics(True)

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    net.write_html(str(output), notebook=False, open_browser=False)
    return output
