"""Fusion operates on eligible movies for one query, after seen-film exclusion."""
import json
import numpy as np
from scipy.stats import rankdata
from .data_loader import OUTPUT

FAMILIES = ("Weighted", "RRF", "Adaptive")
REFERENCE = "Original hybrid"


def selection():
    return json.loads((OUTPUT / "selection.json").read_text(encoding="utf-8"))


def relative_scores(values, eligible, reciprocal=False):
    mask = eligible & (values > 0)
    scaled = np.zeros_like(values)
    if mask.any():
        if reciprocal:
            # Average ranks keep exact ties together. Rank one maps to one.
            scaled[mask] = 61 / (60 + rankdata(-values[mask], method="average"))
        else:
            scaled[mask] = values[mask] / values[mask].max()
    return scaled


def fuse(content, collaborative, supported, eligible, seed_counts, family, weight):
    if family == REFERENCE:
        return np.where(supported > 0, weight * content + (1-weight) * collaborative, content)
    if family not in FAMILIES:
        raise ValueError(f"Unknown fusion family: {family}")
    if weight == 1 or not np.any(collaborative[eligible] > 0):
        return content.copy()
    if weight == 0 or not np.any(content[eligible] > 0):
        return collaborative.copy()
    c = relative_scores(content, eligible, family == "RRF")
    f = relative_scores(collaborative, eligible, family == "RRF")
    if family == "Adaptive":
        # Lower seed support shifts the whole request towards content; missing
        # evidence for an individual candidate never earns it a scoring bonus.
        confidence = np.mean(seed_counts / (seed_counts + 10))
        weight = 1 - (1-weight) * confidence
    return weight * c + (1-weight) * f

