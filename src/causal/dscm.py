"""Provenance-tagged Dynamic Structural Causal Model."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Tuple

import networkx as nx


class ProvenanceTier(Enum):
    PHYS = "phys"
    PROT = "prot"
    OBS = "obs"
    INT = "int"
    ASM = "asm"


@dataclass
class DSCMEdge:
    source: str
    target: str
    lag: int
    tier: ProvenanceTier
    evidence: str = ""


@dataclass
class ProvenanceTaggedDSCM:
    """Time-homogeneous DSCM with provenance tags on every edge and lag.

    This is a scaffolding implementation. Fit methods are left as TODO and
    will be filled in during the experimental phase.
    """

    nodes: List[str] = field(default_factory=list)
    edges: List[DSCMEdge] = field(default_factory=list)

    def add_edge(self, edge: DSCMEdge) -> None:
        if edge.source not in self.nodes:
            self.nodes.append(edge.source)
        if edge.target not in self.nodes:
            self.nodes.append(edge.target)
        self.edges.append(edge)

    def restrict_to_tiers(
        self, tiers: Iterable[ProvenanceTier]
    ) -> "ProvenanceTaggedDSCM":
        allowed = set(tiers)
        sub = ProvenanceTaggedDSCM(nodes=list(self.nodes))
        for e in self.edges:
            if e.tier in allowed:
                sub.add_edge(e)
        return sub

    def to_networkx(self) -> nx.MultiDiGraph:
        g = nx.MultiDiGraph()
        g.add_nodes_from(self.nodes)
        for e in self.edges:
            g.add_edge(e.source, e.target, lag=e.lag, tier=e.tier.value)
        return g

    def discover_observational(self, data_frame) -> None:
        """Populate OBS-tier edges via PCMCI+.

        TODO: Implement PCMCI+ discovery using Tigramite or a native
        reimplementation that honors the DSCM's existing phys/prot edges
        as a prior.
        """
        raise NotImplementedError

    def validate_interventional(
        self, intervention_log, candidate_edges: List[DSCMEdge]
    ) -> Dict[Tuple[str, str, int], ProvenanceTier]:
        """Upgrade or demote candidate edges based on controlled do-interventions.

        TODO: Implement intervention-based edge validation.
        """
        raise NotImplementedError
