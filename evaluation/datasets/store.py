from typing import List

from evaluation.datasets.models import Evidence


class EvidenceStore:
    def __init__(self):
        self._evidences: List[Evidence] = []

    def add(self, evidence: Evidence):
        self._evidences.append(evidence)

    def get_all(self):
        return self._evidences

    def clear(self):
        self._evidences.clear()