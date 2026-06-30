from __future__ import annotations

from .models import (
    DiagnosisGapRecord,
    DiagnosisInputRecord,
    DiagnosisResultRecord,
    OptimizationRecommendationRecord,
)


class DiagnosisInputRepository:
    def save(self, record: DiagnosisInputRecord) -> DiagnosisInputRecord:
        raise NotImplementedError

    def get(self, diagnosis_id: str) -> DiagnosisInputRecord | None:
        raise NotImplementedError


class InMemoryDiagnosisInputRepository(DiagnosisInputRepository):
    def __init__(self) -> None:
        self._records: dict[str, DiagnosisInputRecord] = {}

    def save(self, record: DiagnosisInputRecord) -> DiagnosisInputRecord:
        self._records[record.id] = record
        return record

    def get(self, diagnosis_id: str) -> DiagnosisInputRecord | None:
        return self._records.get(diagnosis_id)


class DiagnosisGapRepository:
    def save(self, record: DiagnosisGapRecord) -> DiagnosisGapRecord:
        raise NotImplementedError

    def get(self, diagnosis_id: str) -> DiagnosisGapRecord | None:
        raise NotImplementedError


class InMemoryDiagnosisGapRepository(DiagnosisGapRepository):
    def __init__(self) -> None:
        self._records: dict[str, DiagnosisGapRecord] = {}

    def save(self, record: DiagnosisGapRecord) -> DiagnosisGapRecord:
        self._records[record.id] = record
        return record

    def get(self, diagnosis_id: str) -> DiagnosisGapRecord | None:
        return self._records.get(diagnosis_id)


class DiagnosisResultRepository:
    def save(self, record: DiagnosisResultRecord) -> DiagnosisResultRecord:
        raise NotImplementedError

    def get(self, diagnosis_id: str) -> DiagnosisResultRecord | None:
        raise NotImplementedError

    def all(self) -> tuple[DiagnosisResultRecord, ...]:
        raise NotImplementedError


class InMemoryDiagnosisResultRepository(DiagnosisResultRepository):
    def __init__(self) -> None:
        self._records: dict[str, DiagnosisResultRecord] = {}

    def save(self, record: DiagnosisResultRecord) -> DiagnosisResultRecord:
        self._records[record.id] = record
        return record

    def get(self, diagnosis_id: str) -> DiagnosisResultRecord | None:
        return self._records.get(diagnosis_id)

    def all(self) -> tuple[DiagnosisResultRecord, ...]:
        return tuple(self._records.values())


class OptimizationRecommendationRepository:
    def save(
        self, record: OptimizationRecommendationRecord
    ) -> OptimizationRecommendationRecord:
        raise NotImplementedError

    def get(self, diagnosis_id: str) -> OptimizationRecommendationRecord | None:
        raise NotImplementedError

    def all(self) -> tuple[OptimizationRecommendationRecord, ...]:
        raise NotImplementedError


class InMemoryOptimizationRecommendationRepository(OptimizationRecommendationRepository):
    def __init__(self) -> None:
        self._records: dict[str, OptimizationRecommendationRecord] = {}

    def save(
        self, record: OptimizationRecommendationRecord
    ) -> OptimizationRecommendationRecord:
        self._records[record.id] = record
        return record

    def get(self, diagnosis_id: str) -> OptimizationRecommendationRecord | None:
        return self._records.get(diagnosis_id)

    def all(self) -> tuple[OptimizationRecommendationRecord, ...]:
        return tuple(self._records.values())
