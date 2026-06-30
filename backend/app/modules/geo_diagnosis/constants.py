from enum import StrEnum


class TriggerType(StrEnum):
    NEW_PRODUCT = "new_product"
    AI_DETECTION_COMPLETED = "ai_detection_completed"
    PERIODIC = "periodic"
    MANUAL = "manual"


class InputDimension(StrEnum):
    PRODUCT_PROFILE = "product_profile"
    PRODUCT_PARAMETERS = "product_parameters"
    EVIDENCE = "evidence"
    PROMPTS = "prompts"
    CONTENT_COVERAGE = "content_coverage"
    AI_DETECTION = "ai_detection"
    TECH_DISCOVERABILITY = "tech_discoverability"
    COMPETITOR_BASELINE = "competitor_baseline"
    RULE_CONFIG = "rule_config"


class AggregationStatus(StrEnum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"


class MissingReason(StrEnum):
    REQUIRED_MISSING = "required_missing"
    OPTIONAL_UNAVAILABLE = "optional_unavailable"


class GapType(StrEnum):
    PRODUCT_PROFILE = "product_profile"
    EVIDENCE = "evidence"
    CONTENT = "content"
    TECHNICAL = "technical"
    AI_PERFORMANCE = "ai_performance"
    COMPETITOR = "competitor"
    COMPLIANCE = "compliance"
    RETEST = "retest"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EvidenceLevel(StrEnum):
    CONFIRMED = "confirmed"
    LIKELY = "likely"
    SUSPECTED = "suspected"
    MANUAL_REQUIRED = "manual_required"


class RelatedObjectType(StrEnum):
    PRODUCT = "product"
    PARAMETER = "parameter"
    SELLING_POINT = "selling_point"
    PROMPT = "prompt"
    CONTENT = "content"
    EVIDENCE = "evidence"
    PAGE = "page"
    AI_DETECTION = "ai_detection"
    COMPETITOR = "competitor"
    INPUT_DIMENSION = "input_dimension"


class DiagnosisStatus(StrEnum):
    COMPLETED = "completed"
    PARTIAL = "partial"


class ScoreDimension(StrEnum):
    PRODUCT_PROFILE = "product_profile"
    EVIDENCE = "evidence"
    CONTENT_COVERAGE = "content_coverage"
    TECH_DISCOVERABILITY = "tech_discoverability"
    AI_RECOMMENDATION = "ai_recommendation"
    COMPETITOR = "competitor"


class RecommendationType(StrEnum):
    CONTENT_CREATION = "content_creation"
    PRODUCT_DATA_COMPLETION = "product_data_completion"
    TECH_DISCOVERABILITY = "tech_discoverability"
    EVIDENCE_SUPPLEMENT = "evidence_supplement"
    RETEST = "retest"
    MANUAL_ANALYSIS = "manual_analysis"


class WorkbenchType(StrEnum):
    CONTENT_STUDIO = "content_studio"
    PRODUCT_DATA = "product_data"
    TECH_DISCOVERABILITY = "tech_discoverability"
    EVIDENCE_LIBRARY = "evidence_library"
    RETEST_TASK = "retest_task"
    MANUAL_REVIEW = "manual_review"


class RecommendationStatus(StrEnum):
    TASK_CANDIDATE = "task_candidate"
    ANALYSIS_CANDIDATE = "analysis_candidate"
    MANUAL_REQUIRED = "manual_required"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


DEFAULT_SCORE_WEIGHTS = {
    ScoreDimension.PRODUCT_PROFILE: 1.0,
    ScoreDimension.EVIDENCE: 1.0,
    ScoreDimension.CONTENT_COVERAGE: 1.0,
    ScoreDimension.TECH_DISCOVERABILITY: 1.0,
    ScoreDimension.AI_RECOMMENDATION: 1.0,
    ScoreDimension.COMPETITOR: 1.0,
}


REQUIRED_DIMENSIONS = frozenset(
    {
        InputDimension.PRODUCT_PROFILE,
        InputDimension.PRODUCT_PARAMETERS,
        InputDimension.EVIDENCE,
        InputDimension.PROMPTS,
        InputDimension.CONTENT_COVERAGE,
        InputDimension.RULE_CONFIG,
    }
)

OPTIONAL_DIMENSIONS = frozenset(
    {
        InputDimension.AI_DETECTION,
        InputDimension.TECH_DISCOVERABILITY,
        InputDimension.COMPETITOR_BASELINE,
    }
)
