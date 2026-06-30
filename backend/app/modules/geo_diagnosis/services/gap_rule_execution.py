from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..constants import (
    EvidenceLevel,
    GapType,
    InputDimension,
    MissingReason,
    RelatedObjectType,
    Severity,
)
from ..models import DiagnosisGapRecord
from ..repositories import DiagnosisGapRepository
from ..schemas import DiagnosisGapItem, DiagnosisInputSnapshot, MissingDimension, RelatedObject


class GapRuleExecutionService:
    def __init__(self, repository: DiagnosisGapRepository | None = None) -> None:
        self.repository = repository

    def execute(self, snapshot: DiagnosisInputSnapshot) -> tuple[DiagnosisGapItem, ...]:
        items: list[DiagnosisGapItem] = []
        items.extend(self._product_profile_gaps(snapshot))
        items.extend(self._evidence_gaps(snapshot))
        items.extend(self._content_gaps(snapshot))
        items.extend(self._technical_gaps(snapshot))
        items.extend(self._ai_performance_gaps(snapshot))
        items.extend(self._competitor_gaps(snapshot))
        items.extend(self._compliance_gaps(snapshot))
        items.extend(self._retest_gaps(snapshot.missing_dimensions, snapshot))
        result = tuple(items)
        if self.repository is not None:
            self.repository.save(
                DiagnosisGapRecord(
                    diagnosis_id=snapshot.context.diagnosis_id,
                    tenant_id=snapshot.context.tenant_id,
                    product_id=snapshot.context.product_id,
                    items=result,
                )
            )
        return result

    def _product_profile_gaps(
        self, snapshot: DiagnosisInputSnapshot
    ) -> Iterable[DiagnosisGapItem]:
        data = self._data(snapshot, InputDimension.PRODUCT_PROFILE)
        missing_fields = [
            field
            for field in ("target_audience", "core_scenarios")
            if self._is_blank(data.get(field))
        ]
        for field in missing_fields:
            yield self._item(
                snapshot,
                GapType.PRODUCT_PROFILE,
                Severity.HIGH,
                EvidenceLevel.CONFIRMED,
                "PRODUCT_FIELD_MISSING",
                f"商品资料缺少 {field}",
                f"商品基础资料字段 {field} 为空。",
                "补全商品目标人群和核心场景等基础资料。",
                RelatedObject(RelatedObjectType.PRODUCT, snapshot.context.product_id),
            )
        for parameter in data.get("parameters", []):
            if parameter.get("priority") == "P0" and self._is_blank(parameter.get("value")):
                yield self._item(
                    snapshot,
                    GapType.PRODUCT_PROFILE,
                    Severity.HIGH,
                    EvidenceLevel.CONFIRMED,
                    "P0_PARAMETER_MISSING",
                    f"P0 参数缺失：{parameter.get('name', 'unknown')}",
                    "P0 参数为空，会影响商品资料完整度。",
                    "补齐 P0 参数值。",
                    RelatedObject(
                        RelatedObjectType.PARAMETER,
                        str(parameter.get("id") or parameter.get("name") or "unknown"),
                        parameter.get("name"),
                    ),
                )

    def _evidence_gaps(self, snapshot: DiagnosisInputSnapshot) -> Iterable[DiagnosisGapItem]:
        for evidence in self._data(snapshot, InputDimension.EVIDENCE).get("items", []):
            evidence_id = str(evidence.get("id") or evidence.get("name") or "unknown")
            if evidence.get("expired"):
                yield self._item(
                    snapshot,
                    GapType.EVIDENCE,
                    Severity.MEDIUM,
                    EvidenceLevel.CONFIRMED,
                    "EVIDENCE_EXPIRED",
                    f"证据已过期：{evidence_id}",
                    "证据有效期已过，不能作为稳定诊断依据。",
                    "替换或更新证据。",
                    RelatedObject(RelatedObjectType.EVIDENCE, evidence_id),
                )
            if evidence.get("public_available") is False:
                yield self._item(
                    snapshot,
                    GapType.EVIDENCE,
                    Severity.HIGH,
                    EvidenceLevel.CONFIRMED,
                    "EVIDENCE_NOT_PUBLIC",
                    f"证据不可公开：{evidence_id}",
                    "不可公开证据不能直接作为对外内容素材。",
                    "替换公开证据或改为内部参考。",
                    RelatedObject(RelatedObjectType.EVIDENCE, evidence_id),
                )
        for selling_point in self._data(snapshot, InputDimension.PRODUCT_PARAMETERS).get(
            "selling_points", []
        ):
            if not selling_point.get("evidence_ids"):
                yield self._item(
                    snapshot,
                    GapType.EVIDENCE,
                    Severity.HIGH,
                    EvidenceLevel.CONFIRMED,
                    "SELLING_POINT_WITHOUT_EVIDENCE",
                    f"卖点无证据：{selling_point.get('name', 'unknown')}",
                    "卖点没有绑定证据，不能直接默认可用。",
                    "补充卖点证据。",
                    RelatedObject(
                        RelatedObjectType.SELLING_POINT,
                        str(selling_point.get("id") or selling_point.get("name") or "unknown"),
                        selling_point.get("name"),
                    ),
                )

    def _content_gaps(self, snapshot: DiagnosisInputSnapshot) -> Iterable[DiagnosisGapItem]:
        covered = set(
            self._data(snapshot, InputDimension.CONTENT_COVERAGE).get("covered_prompt_ids", [])
        )
        for prompt in self._data(snapshot, InputDimension.PROMPTS).get("items", []):
            prompt_id = str(prompt.get("id") or prompt.get("text") or "unknown")
            if prompt.get("priority") == "P0" and prompt_id not in covered:
                yield self._item(
                    snapshot,
                    GapType.CONTENT,
                    Severity.HIGH,
                    EvidenceLevel.CONFIRMED,
                    "P0_PROMPT_WITHOUT_CONTENT",
                    f"P0 Prompt 缺少内容覆盖：{prompt_id}",
                    "P0 Prompt 没有关联已发布内容。",
                    "创建或补充覆盖该 Prompt 的内容。",
                    RelatedObject(RelatedObjectType.PROMPT, prompt_id),
                )

    def _technical_gaps(self, snapshot: DiagnosisInputSnapshot) -> Iterable[DiagnosisGapItem]:
        data = self._data(snapshot, InputDimension.TECH_DISCOVERABILITY)
        checks = (
            ("has_product_schema", False, "PRODUCT_SCHEMA_MISSING", "商品页缺少 Product Schema"),
            ("parameters_in_html", False, "PARAMETERS_NOT_IN_HTML", "参数未以 HTML 结构呈现"),
            ("page_accessible", False, "PAGE_NOT_ACCESSIBLE", "商品页不可访问"),
            ("crawler_accessible", False, "CRAWLER_NOT_ACCESSIBLE", "爬虫不可访问商品页"),
        )
        for key, bad_value, rule_code, description in checks:
            if data.get(key) is bad_value:
                yield self._item(
                    snapshot,
                    GapType.TECHNICAL,
                    Severity.HIGH,
                    EvidenceLevel.CONFIRMED,
                    rule_code,
                    description,
                    f"技术可发现性检查 {key} 未通过。",
                    "修复商品页结构化数据、参数 HTML 呈现或访问性配置。",
                    RelatedObject(RelatedObjectType.PAGE, snapshot.context.product_id),
                )

    def _ai_performance_gaps(
        self, snapshot: DiagnosisInputSnapshot
    ) -> Iterable[DiagnosisGapItem]:
        for result in self._data(snapshot, InputDimension.AI_DETECTION).get("results", []):
            prompt_id = str(result.get("prompt_id") or "unknown")
            if result.get("mentioned") is False:
                yield self._ai_item(snapshot, prompt_id, "AI_NOT_MENTIONED", "AI 回答未提及我方商品")
            if result.get("recommended") is False:
                yield self._ai_item(
                    snapshot, prompt_id, "AI_MENTIONED_NOT_RECOMMENDED", "AI 提及但未推荐我方商品"
                )
            if result.get("cites_competitor") and not result.get("cites_own"):
                yield self._ai_item(
                    snapshot,
                    prompt_id,
                    "AI_CITES_COMPETITOR_ONLY",
                    "AI 引用竞品但未引用我方",
                )
            if result.get("negative_sentiment"):
                yield self._ai_item(snapshot, prompt_id, "AI_NEGATIVE_SENTIMENT", "AI 情绪倾向负向")

    def _competitor_gaps(
        self, snapshot: DiagnosisInputSnapshot
    ) -> Iterable[DiagnosisGapItem]:
        for gap in self._data(snapshot, InputDimension.COMPETITOR_BASELINE).get("gaps", []):
            competitor_id = str(gap.get("competitor_id") or "unknown")
            yield self._item(
                snapshot,
                GapType.COMPETITOR,
                Severity.MEDIUM,
                EvidenceLevel.MANUAL_REQUIRED
                if gap.get("needs_manual_review")
                else EvidenceLevel.LIKELY,
                "COMPETITOR_GAP",
                f"竞品差距：{competitor_id}",
                str(gap.get("reason") or "竞品参数、内容或 AI 推荐理由存在差距。"),
                "人工确认差距真实性后制定优化动作。",
                RelatedObject(RelatedObjectType.COMPETITOR, competitor_id),
            )

    def _compliance_gaps(
        self, snapshot: DiagnosisInputSnapshot
    ) -> Iterable[DiagnosisGapItem]:
        for evidence in self._data(snapshot, InputDimension.EVIDENCE).get("items", []):
            if evidence.get("used_in_public_content") and evidence.get("public_available") is False:
                evidence_id = str(evidence.get("id") or "unknown")
                yield self._item(
                    snapshot,
                    GapType.COMPLIANCE,
                    Severity.HIGH,
                    EvidenceLevel.CONFIRMED,
                    "PRIVATE_EVIDENCE_PUBLIC_USE",
                    f"不可公开证据被用于对外内容：{evidence_id}",
                    "不可公开证据不能在对外建议中被当作可直接引用素材。",
                    "移除对外引用或替换为公开证据。",
                    RelatedObject(RelatedObjectType.EVIDENCE, evidence_id),
                )

    def _retest_gaps(
        self,
        missing_dimensions: tuple[MissingDimension, ...],
        snapshot: DiagnosisInputSnapshot,
    ) -> Iterable[DiagnosisGapItem]:
        for missing in missing_dimensions:
            yield self._item(
                snapshot,
                GapType.RETEST,
                Severity.MEDIUM,
                EvidenceLevel.MANUAL_REQUIRED
                if missing.reason == MissingReason.REQUIRED_MISSING
                else EvidenceLevel.SUSPECTED,
                "INPUT_DIMENSION_UNAVAILABLE",
                f"输入维度不可用：{missing.dimension.value}",
                missing.message,
                "补齐输入或安排复测后重新诊断。",
                RelatedObject(RelatedObjectType.INPUT_DIMENSION, missing.dimension.value),
            )

    def _ai_item(
        self,
        snapshot: DiagnosisInputSnapshot,
        prompt_id: str,
        rule_code: str,
        description: str,
    ) -> DiagnosisGapItem:
        return self._item(
            snapshot,
            GapType.AI_PERFORMANCE,
            Severity.HIGH,
            EvidenceLevel.CONFIRMED,
            rule_code,
            description,
            "AI 推荐检测结果命中表现缺口。",
            "补充内容、证据或复测 AI 推荐表现。",
            RelatedObject(RelatedObjectType.PROMPT, prompt_id),
        )

    def _item(
        self,
        snapshot: DiagnosisInputSnapshot,
        gap_type: GapType,
        severity: Severity,
        evidence_level: EvidenceLevel,
        rule_code: str,
        description: str,
        reason: str,
        suggested_action: str,
        *related_objects: RelatedObject,
    ) -> DiagnosisGapItem:
        return DiagnosisGapItem(
            diagnosis_id=snapshot.context.diagnosis_id,
            tenant_id=snapshot.context.tenant_id,
            product_id=snapshot.context.product_id,
            gap_type=gap_type,
            severity=severity,
            evidence_level=evidence_level,
            rule_code=rule_code,
            description=description,
            reason=reason,
            suggested_action=suggested_action,
            related_objects=tuple(related_objects),
        )

    def _data(
        self, snapshot: DiagnosisInputSnapshot, dimension: InputDimension
    ) -> dict[str, Any]:
        payload = snapshot.payloads.get(dimension)
        if payload is None:
            return {}
        if isinstance(payload.data, dict):
            return payload.data
        return {}

    def _is_blank(self, value: Any) -> bool:
        return value is None or value == "" or value == []
