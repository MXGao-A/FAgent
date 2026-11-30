"""Cluster-level redundancy: is a candidate a copy of a GROUP of existing features?

Pairwise correlation misses a factor whose information is spread over several features, each correlated below the
threshold. Here the library (Alpha158 + accepted factors) is grouped by average-linkage hierarchical clustering on
1 - |rank correlation|, cut where the average within-cluster |correlation| falls below CLUSTER_LINK; each cluster is
represented by the first principal component of its members' daily ranks. A candidate is redundant if its daily rank
correlates with any representative at |corr| >= MAX_CLUSTER_CORR. A singleton cluster is the feature itself, so the
pairwise check is contained in this one.

Correlations are computed on every 4th mining day (pooled over days, ranks centred within each day).
"""
from __future__ import annotations

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from .setup import CLUSTER_LINK


def _unit(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=0, keepdims=True), 1e-12)


class Clusters:
    def __init__(self, un, lib: dict[str, str], step: int = 4):
        self.un = un
        self.sub = (un.day % step) == 0
        self.names = list(lib)
        self.x = _unit(np.column_stack([self.zsub(un.ws.column(e)) for e in lib.values()]))
        self._build()

    def zsub(self, col) -> np.ndarray:
        return self.un.z(np.asarray(col, dtype=float))[self.sub]

    def _build(self) -> None:
        c = np.clip(np.abs(self.x.T @ self.x), 0, 1)
        d = 1 - c
        np.fill_diagonal(d, 0)
        labels = fcluster(linkage(squareform(d, checks=False), "average"), t=1 - CLUSTER_LINK, criterion="distance")
        reps, self.members = [], []
        for k in np.unique(labels):
            idx = np.flatnonzero(labels == k)
            m = self.x[:, idx]
            if len(idx) > 1:
                m = m * np.sign(m.T @ m[:, :1]).T             # align signs with the first member
                u, _, _ = np.linalg.svd(m, full_matrices=False)
                rep = u[:, 0]
            else:
                rep = m[:, 0]
            reps.append(rep)
            self.members.append([self.names[i] for i in idx])
        self.reps = _unit(np.column_stack(reps))

    def max_corr(self, zsub: np.ndarray) -> tuple[float, list[str]]:
        """Largest |corr| of a candidate with a cluster representative, and that cluster's members."""
        v = _unit(zsub[:, None])[:, 0]
        c = np.abs(self.reps.T @ v)
        k = int(np.argmax(c))
        return float(c[k]), self.members[k]

    def add(self, name: str, zsub: np.ndarray) -> None:
        self.names.append(name)
        self.x = np.column_stack([self.x, _unit(zsub[:, None])])
        self._build()

    @property
    def n_clusters(self) -> int:
        return self.reps.shape[1]
