from __future__ import annotations

import logging

import networkx as nx

logger = logging.getLogger(__name__)


def build_graph_from_edges(edges: list[tuple[str, str, float]]) -> nx.DiGraph:
    G = nx.DiGraph()
    for src, dst, w in edges:
        if G.has_edge(src, dst):
            G[src][dst]["weight"] += w
        else:
            G.add_edge(src, dst, weight=w)
    return G


def graph_risk_scores(G: nx.DiGraph) -> dict[str, float]:
    """Combine degree centrality and cycle hints into per-node risk in [0,1]."""
    if G.number_of_nodes() == 0:
        return {}
    deg = dict(G.degree())
    max_deg = max(deg.values()) if deg else 1
    risks: dict[str, float] = {}
    cycle_nodes: set[str] = set()
    if G.number_of_nodes() <= 35:
        try:
            cycles = list(nx.simple_cycles(G))
            for c in cycles[:500]:
                cycle_nodes.update(c)
        except Exception as e:  # noqa: BLE001
            logger.warning("Cycle detection skipped: %s", e)

    for n in G.nodes():
        d_norm = deg.get(n, 0) / max_deg
        cycle_boost = 0.35 if n in cycle_nodes else 0.0
        # dense neighborhoods: small undirected clustering proxy
        u = G.to_undirected()
        try:
            c = nx.clustering(u, n)
        except Exception:  # noqa: BLE001
            c = 0.0
        cluster_boost = 0.25 * float(c)
        risks[n] = float(min(1.0, 0.4 * d_norm + cycle_boost + cluster_boost))
    return risks


def transaction_graph_risk(card_id: str, merchant_id: str, node_risks: dict[str, float]) -> float:
    c = node_risks.get(card_id, 0.0)
    m = node_risks.get(merchant_id, 0.0)
    return float(min(1.0, 0.6 * c + 0.4 * m))


def graph_payload(G: nx.DiGraph, node_risks: dict[str, float], top_k: int = 80):
    """Nodes/edges for API + frontend D3."""
    nodes = []
    for n in list(G.nodes())[:200]:
        deg = int(G.degree(n))
        r = node_risks.get(n, 0.0)
        nodes.append(
            {
                "id": n,
                "label": n[:12],
                "risk": r,
                "degree": deg,
                "suspicious": r > 0.55 or deg > 8,
            }
        )
    edges = []
    for u, v, data in list(G.edges(data=True))[:400]:
        edges.append(
            {
                "source": u,
                "target": v,
                "weight": float(data.get("weight", 1.0)),
            }
        )
    metrics = {
        "num_nodes": G.number_of_nodes(),
        "num_edges": G.number_of_edges(),
        "high_risk_nodes": sum(1 for n in nodes if n["suspicious"]),
    }
    return nodes, edges, metrics
