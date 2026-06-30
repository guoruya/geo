from __future__ import annotations

from collections.abc import Mapping

from ..constants import (
    DEFAULT_SCORE_WEIGHTS,
    GapType,
    InputDimension,
    ScoreDimension,
    Severity,
)
from ..schemas import DiagnosisGapItem, DimensionScore


GAP_SCORE_DIMENSIONS: Mapping[GapType, ScoreDimension] = {
    GapType.PRODUCT_PROFILE: ScoreDimension.PRODUCT_PROFILE,
    GapType.EVIDENCE: ScoreDimension.EVIDENCE,
    GapType.COMPLIANCE: ScoreDimension.EVIDENCE,
    GapType.CONTENT: ScoreDimension.CONTENT_COVERAGE,
    GapType.TECHNICAL: ScoreDimension.TECH_DISCOVERABILITY,
    GapType.AI_PERFORMANCE: ScoreDimension.AI_RECOMMENDATION,
    GapType.COMPETITOR: ScoreDimension.COMPETITOR,
}

UNDETERMINED_SCORE_DIMENSIONS: Mapping[InputDimension, ScoreDimension] = {
    InputDimension.AI_DETECTION: ScoreDimension.AI_RECOMMENDATION,
    InputDimension.TECH_DISCOVERABILITY: ScoreDimension.TECH_DISCOVERABILITY,
    InputDimension.COMPETITOR_BASELINE: ScoreDimension.COMPETITOR,
}

SEVERITY_PENALTIES = {
    Severity.HIGH: 20.0,
    Severity.MEDIUM: 10.0,
    Severity.LOW: 5.0,
}


class ScoreCalculationService:
    def calculate_dimensions(
        self,
        items: tuple[DiagnosisGapItem, ...],
        undetermined_inputs: tuple[InputDimension, ...],
    ) -> tuple[DimensionScore, ...]:
        undetermined_scores = {
            UNDETERMINED_SCORE_DIMENSIONS[dimension]
            for dimension in undetermined_inputs
            if dimension in UNDETERMINED_SCORE_DIMENSIONS
        }
        scores: list[DimensionScore] = []
        for dimension in ScoreDimension:
            if dimension in undetermined_scores:
                scores.append(
                    DimensionScore(
                        dimension=dimension,
                        score=None,
                        undetermined=True,
                        reason="input dimension unavailable",
                    )
                )
                continue
            penalty = sum(
                SEVERITY_PENALTIES[item.severity]
                for item in items
                if GAP_SCORE_DIMENSIONS.get(item.gap_type) == dimension
            )
            scores.append(
                DimensionScore(
                    dimension=dimension,
                    score=max(0.0, 100.0 - penalty),
                )
            )
        return tuple(scores)

    def calculate_total(self, dimension_scores: tuple[DimensionScore, ...]) -> float | None:
        determined = [score for score in dimension_scores if not score.undetermined]
        if not determined:
            return None
        weighted_total = sum(
            (score.score or 0.0) * DEFAULT_SCORE_WEIGHTS[score.dimension]
            for score in determined
        )
        weight = sum(DEFAULT_SCORE_WEIGHTS[score.dimension] for score in determined)
        return round(weighted_total / weight, 2)
