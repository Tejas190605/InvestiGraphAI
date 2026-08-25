import datetime
import logging
from typing import Any
import uuid

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session as SQLAlchemySession

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.models.anomaly import AnomalyScore, InvestigationPriority, MLRun, MLRunStatus
from app.models.case import Case
from app.models.entity import CanonicalEntity
from app.repositories.anomaly import AnomalyRepository
from app.schemas.anomaly import (
    AnomalyScoreItem,
    AnomalySummaryResponse,
    EntityAnomalyDetailResponse,
    FeatureDeviationItem,
    MLRunResponse,
    PriorityDistributionItem,
    RiskIndicatorItem,
)
from app.services.ml_features import FEATURE_LABELS, FEATURE_NAMES, MLFeatureExtractor

logger = logging.getLogger(__name__)

MIN_ENTITIES_FOR_ML = 5


class AnomalyDetectionService:
    """Service to run explainable ML Anomaly Detection using Isolation Forest & Risk Indicators."""

    def __init__(
        self,
        settings: Settings,
        repository: AnomalyRepository | None = None,
        feature_extractor: MLFeatureExtractor | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repository or AnomalyRepository()
        self.feature_extractor = feature_extractor or MLFeatureExtractor(settings)

    def _authorize_case_access(
        self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any
    ) -> Case:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise ApplicationError("CASE_NOT_FOUND", f"Case {case_id} not found.", 404)

        user_role = getattr(current_user, "role", "ANALYST")
        if user_role == "ADMIN":
            return case

        from app.models.case import CaseMember
        membership = (
            db.query(CaseMember)
            .filter(CaseMember.case_id == case_id, CaseMember.user_id == current_user.id)
            .first()
        )
        if not membership:
            raise ApplicationError("FORBIDDEN", f"User does not have access to case {case_id}.", 403)
        return case

    def run_analysis(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        n_estimators: int = 200,
        contamination: float | str = "auto",
    ) -> tuple[MLRun, list[AnomalyScore]]:
        """
        Execute ML feature extraction, Isolation Forest modeling, risk indicator scoring,
        and persistence for a case.
        """
        self._authorize_case_access(db, case_id, current_user)

        # Create PENDING ML run
        ml_run = self.repo.create_ml_run(
            db=db,
            case_id=case_id,
            created_by_id=current_user.id,
            parameters={
                "n_estimators": n_estimators,
                "contamination": str(contamination),
                "random_state": 42,
            },
            feature_names=FEATURE_NAMES,
        )

        try:
            # Extract features
            entities, feature_matrix, entity_features, case_baselines = (
                self.feature_extractor.extract_case_features(db, case_id)
            )

            entity_count = len(entities)

            # Check small data requirement
            if entity_count < MIN_ENTITIES_FOR_ML:
                msg = (
                    f"Case contains {entity_count} entities, which is below the minimum threshold "
                    f"of {MIN_ENTITIES_FOR_ML} entities required for statistically meaningful Isolation Forest ML analysis."
                )
                self.repo.mark_run_insufficient_data(db, ml_run, entity_count=entity_count, message=msg)
                return ml_run, []

            # Preprocess features with StandardScaler
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(feature_matrix)

            # Fit Isolation Forest
            model = IsolationForest(
                n_estimators=n_estimators,
                contamination=contamination if contamination != "auto" else "auto",
                random_state=42,
            )
            model.fit(X_scaled)

            # Raw anomaly scores (lower = more anomalous)
            raw_scores = model.score_samples(X_scaled)

            # Min-Max normalize raw scores to [0.0, 1.0] where 1.0 = most anomalous
            score_min = np.min(raw_scores)
            score_max = np.max(raw_scores)
            score_range = score_max - score_min

            if score_range > 1e-9:
                normalized_scores = 1.0 - ((raw_scores - score_min) / score_range)
            else:
                normalized_scores = np.full(entity_count, 0.5)

            # Compute risk indicators, explanations, and investigation scores per entity
            anomaly_score_records: list[AnomalyScore] = []

            for idx, entity in enumerate(entities):
                anom_score = float(np.clip(normalized_scores[idx], 0.0, 1.0))
                raw_sc = float(raw_scores[idx])
                feat_dict = entity_features[idx]

                # Compute risk indicators
                indicators = self._compute_risk_indicators(feat_dict, case_baselines)

                # Generate feature explanations
                explanations = self._generate_explanations(feat_dict, case_baselines, anom_score)

                # Compute combined investigation score
                inv_score, priority = self._compute_investigation_score(
                    anom_score, indicators, feat_dict
                )

                score_rec = AnomalyScore(
                    id=uuid.uuid4(),
                    ml_run_id=ml_run.id,
                    case_id=case_id,
                    entity_id=entity.id,
                    anomaly_score=round(anom_score, 4),
                    investigation_score=round(inv_score, 4),
                    priority=priority.value,
                    raw_score=round(raw_sc, 4),
                    feature_snapshot_json=feat_dict,
                    explanations_json=explanations,
                    indicators_json=[ind.model_dump() for ind in indicators],
                    created_at=datetime.datetime.now(datetime.timezone.utc),
                )
                anomaly_score_records.append(score_rec)

            # Save anomaly scores and complete run
            self.repo.save_anomaly_scores(db, anomaly_score_records)
            self.repo.mark_run_completed(db, ml_run, entity_count=entity_count)

            return ml_run, anomaly_score_records

        except Exception as err:
            logger.error(f"Error executing ML run {ml_run.id} for case {case_id}: {err}", exc_info=True)
            self.repo.mark_run_failed(db, ml_run, str(err))
            raise ApplicationError("ML_EXECUTION_FAILED", f"ML analysis failed: {err}", 500) from err

    def _compute_risk_indicators(
        self, feat_dict: dict[str, float], baselines: dict[str, float]
    ) -> list[RiskIndicatorItem]:
        """Compute deterministic rule-based risk indicators for an entity."""
        indicators: list[RiskIndicatorItem] = []

        tx_count = feat_dict.get("transaction_count", 0.0)
        tot_amt = feat_dict.get("total_amount", 0.0)
        high_val_cnt = feat_dict.get("high_value_count", 0.0)
        high_val_rat = feat_dict.get("high_value_ratio", 0.0)
        burst_24h = feat_dict.get("burst_24h_count", 0.0)
        out_deg = feat_dict.get("out_degree", 0.0)
        in_deg = feat_dict.get("in_degree", 0.0)
        pr_val = feat_dict.get("pagerank", 0.0)
        bet_val = feat_dict.get("betweenness", 0.0)
        tx_per_day = feat_dict.get("transactions_per_day", 0.0)

        # 1. HIGH_VALUE_ACTIVITY
        if tot_amt >= 50000.0 or high_val_cnt >= 2:
            indicators.append(
                RiskIndicatorItem(
                    code="HIGH_VALUE_ACTIVITY",
                    label="High-Value Financial Activity",
                    severity="HIGH" if tot_amt >= 100000.0 else "MEDIUM",
                    explanation=f"Entity conducted transfers totaling ${tot_amt:,.2f} with {int(high_val_cnt)} high-value transactions.",
                    feature="total_amount",
                    value=round(tot_amt, 2),
                    threshold=50000.0,
                )
            )

        # 2. RAPID_TRANSACTION_BURST
        if burst_24h >= 5:
            indicators.append(
                RiskIndicatorItem(
                    code="RAPID_TRANSACTION_BURST",
                    label="Rapid Transaction Burst",
                    severity="HIGH" if burst_24h >= 10 else "MEDIUM",
                    explanation=f"Entity generated {int(burst_24h)} transactions within a single 24-hour window.",
                    feature="burst_24h_count",
                    value=int(burst_24h),
                    threshold=5,
                )
            )

        # 3. HIGH_FAN_OUT
        if out_deg >= 4:
            indicators.append(
                RiskIndicatorItem(
                    code="HIGH_FAN_OUT",
                    label="High Outbound Dispersal (Fan-Out)",
                    severity="HIGH" if out_deg >= 8 else "MEDIUM",
                    explanation=f"Entity disbursed transfers to {int(out_deg)} distinct outbound counterparties.",
                    feature="out_degree",
                    value=int(out_deg),
                    threshold=4,
                )
            )

        # 4. HIGH_FAN_IN
        if in_deg >= 4:
            indicators.append(
                RiskIndicatorItem(
                    code="HIGH_FAN_IN",
                    label="High Inbound Aggregation (Fan-In)",
                    severity="HIGH" if in_deg >= 8 else "MEDIUM",
                    explanation=f"Entity aggregated transfers from {int(in_deg)} distinct inbound counterparties.",
                    feature="in_degree",
                    value=int(in_deg),
                    threshold=4,
                )
            )

        # 5. HIGH_GRAPH_CENTRALITY
        if pr_val >= 0.1 or bet_val >= 0.1:
            indicators.append(
                RiskIndicatorItem(
                    code="HIGH_GRAPH_CENTRALITY",
                    label="High Graph Structural Importance",
                    severity="MEDIUM",
                    explanation=f"Entity exhibits elevated graph centrality (PageRank: {pr_val:.3f}, Betweenness: {bet_val:.3f}).",
                    feature="pagerank",
                    value=round(pr_val, 4),
                    threshold=0.10,
                )
            )

        # 6. UNUSUAL_ACTIVITY_CONCENTRATION
        if tx_per_day >= 5.0:
            indicators.append(
                RiskIndicatorItem(
                    code="UNUSUAL_ACTIVITY_CONCENTRATION",
                    label="Unusual Daily Activity Frequency",
                    severity="MEDIUM",
                    explanation=f"Entity averages {tx_per_day:.1f} transactions per active day.",
                    feature="transactions_per_day",
                    value=round(tx_per_day, 1),
                    threshold=5.0,
                )
            )

        # 7. HIGH_VALUE_RATIO_ELEVATED
        if high_val_rat >= 0.5 and tx_count >= 3:
            indicators.append(
                RiskIndicatorItem(
                    code="HIGH_VALUE_RATIO_ELEVATED",
                    label="Elevated High-Value Ratio",
                    severity="MEDIUM",
                    explanation=f"{high_val_rat*100:.1f}% of transactions associated with this entity are high-value transfers.",
                    feature="high_value_ratio",
                    value=round(high_val_rat, 2),
                    threshold=0.50,
                )
            )

        # 8. HIGH_TRANSACTION_VOLUME
        tx_baseline = baselines.get("transaction_count", 1.0)
        if tx_count >= 10 and tx_count >= (tx_baseline * 2.0):
            indicators.append(
                RiskIndicatorItem(
                    code="HIGH_TRANSACTION_VOLUME",
                    label="High Transaction Volume Relative to Case Baseline",
                    severity="MEDIUM",
                    explanation=f"Transaction volume ({int(tx_count)}) is significantly higher than case average ({tx_baseline:.1f}).",
                    feature="transaction_count",
                    value=int(tx_count),
                    threshold=round(tx_baseline * 2.0, 1),
                )
            )

        return indicators

    def _generate_explanations(
        self, feat_dict: dict[str, float], baselines: dict[str, float], anomaly_score: float
    ) -> list[str]:
        """Generate human-readable explanations based on feature deviations."""
        explanations: list[str] = []

        if anomaly_score >= 0.75:
            explanations.append("Entity exhibits strong statistical deviation across multiple behavioral features relative to the case baseline.")
        elif anomaly_score >= 0.50:
            explanations.append("Entity exhibits moderate statistical deviation across behavioral features relative to peer entities.")
        else:
            explanations.append("Entity behavior aligns closely with standard activity patterns in this case.")

        # Specific feature explanations
        for fn in ["total_amount", "burst_24h_count", "out_degree", "in_degree", "transaction_count"]:
            val = feat_dict.get(fn, 0.0)
            base = baselines.get(fn, 0.0)
            label = FEATURE_LABELS.get(fn, fn)
            if base > 0 and val >= base * 2.0:
                explanations.append(f"{label} ({val:,.1f}) is substantially higher than the case baseline average ({base:,.1f}).")

        return explanations

    def _compute_investigation_score(
        self, anomaly_score: float, indicators: list[RiskIndicatorItem], feat_dict: dict[str, float]
    ) -> tuple[float, InvestigationPriority]:
        """Combine anomaly score, risk indicators, and graph metrics into investigation priority."""
        # Severity weights
        sev_weights = {"LOW": 0.05, "MEDIUM": 0.15, "HIGH": 0.30, "CRITICAL": 0.45}
        ind_score = sum(sev_weights.get(ind.severity, 0.10) for ind in indicators)
        ind_component = min(1.0, ind_score)

        # Graph weight
        pr_val = feat_dict.get("pagerank", 0.0)
        bet_val = feat_dict.get("betweenness", 0.0)
        graph_component = min(1.0, (pr_val * 3.0) + (bet_val * 3.0))

        # Weighted score: 50% anomaly score, 35% risk indicators, 15% graph importance
        inv_score = (0.50 * anomaly_score) + (0.35 * ind_component) + (0.15 * graph_component)
        inv_score = float(np.clip(inv_score, 0.0, 1.0))

        if inv_score >= 0.75:
            priority = InvestigationPriority.VERY_HIGH
        elif inv_score >= 0.50:
            priority = InvestigationPriority.HIGH
        elif inv_score >= 0.25:
            priority = InvestigationPriority.MODERATE
        else:
            priority = InvestigationPriority.LOW

        return inv_score, priority

    def get_case_summary(
        self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any
    ) -> AnomalySummaryResponse:
        """Get case-level anomaly detection summary overview."""
        self._authorize_case_access(db, case_id, current_user)

        latest_run = self.repo.get_latest_ml_run(db, case_id)
        if not latest_run:
            return AnomalySummaryResponse(
                case_id=case_id,
                latest_run=None,
                total_entities_analyzed=0,
                anomalous_entities_count=0,
                high_priority_count=0,
                very_high_priority_count=0,
                priority_distribution=[],
                top_anomalous_entities=[],
                has_insufficient_data=False,
                message="No ML anomaly detection analysis has been run for this case yet.",
            )

        run_resp = self._map_ml_run_response(latest_run)

        if latest_run.status == MLRunStatus.INSUFFICIENT_DATA.value:
            return AnomalySummaryResponse(
                case_id=case_id,
                latest_run=run_resp,
                total_entities_analyzed=latest_run.entity_count,
                anomalous_entities_count=0,
                high_priority_count=0,
                very_high_priority_count=0,
                priority_distribution=[],
                top_anomalous_entities=[],
                has_insufficient_data=True,
                message=latest_run.error_message or "Case contains insufficient entities for ML analysis.",
            )

        scores = self.repo.get_anomaly_scores_for_run(db, latest_run.id)
        total_analyzed = len(scores)

        # Count priorities
        priority_counts: dict[str, int] = {"LOW": 0, "MODERATE": 0, "HIGH": 0, "VERY_HIGH": 0}
        for sc in scores:
            p = sc.priority
            priority_counts[p] = priority_counts.get(p, 0) + 1

        dist_items = [
            PriorityDistributionItem(
                priority=p,
                count=count,
                percentage=round((count / total_analyzed) * 100.0, 1) if total_analyzed > 0 else 0.0,
            )
            for p, count in priority_counts.items()
        ]

        top_scores = scores[:10]
        top_items = [self._map_anomaly_score_item(db, sc) for sc in top_scores]

        anomalous_cnt = sum(1 for sc in scores if sc.anomaly_score >= 0.50 or sc.investigation_score >= 0.50)
        high_cnt = priority_counts.get("HIGH", 0)
        very_high_cnt = priority_counts.get("VERY_HIGH", 0)

        return AnomalySummaryResponse(
            case_id=case_id,
            latest_run=run_resp,
            total_entities_analyzed=total_analyzed,
            anomalous_entities_count=anomalous_cnt,
            high_priority_count=high_cnt,
            very_high_priority_count=very_high_cnt,
            priority_distribution=dist_items,
            top_anomalous_entities=top_items,
            has_insufficient_data=False,
        )

    def get_anomaly_scores(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        min_priority: str | None = None,
        top_n: int = 50,
    ) -> list[AnomalyScoreItem]:
        """Get anomaly score list for the latest ML run in a case."""
        self._authorize_case_access(db, case_id, current_user)
        latest_run = self.repo.get_latest_ml_run(db, case_id)
        if not latest_run or latest_run.status != MLRunStatus.COMPLETED.value:
            return []

        scores = self.repo.get_anomaly_scores_for_run(db, latest_run.id, min_priority=min_priority, top_n=top_n)
        return [self._map_anomaly_score_item(db, sc) for sc in scores]

    def get_entity_anomaly_detail(
        self, db: SQLAlchemySession, case_id: uuid.UUID, entity_id: uuid.UUID, current_user: Any
    ) -> EntityAnomalyDetailResponse:
        """Get detailed entity anomaly profile with feature deviations & risk indicators."""
        self._authorize_case_access(db, case_id, current_user)

        entity = db.query(CanonicalEntity).filter(CanonicalEntity.id == entity_id, CanonicalEntity.case_id == case_id).first()
        if not entity:
            raise ApplicationError("ENTITY_NOT_FOUND", f"Entity {entity_id} not found in case.", 404)

        latest_run = self.repo.get_latest_ml_run(db, case_id)
        score_rec = None
        rank = None

        if latest_run and latest_run.status == MLRunStatus.COMPLETED.value:
            all_scores = self.repo.get_anomaly_scores_for_run(db, latest_run.id)
            for idx, sc in enumerate(all_scores):
                if sc.entity_id == entity_id:
                    score_rec = sc
                    rank = idx + 1
                    break

        if not score_rec or not latest_run:
            return EntityAnomalyDetailResponse(
                entity_id=entity.id,
                canonical_name=entity.canonical_name,
                entity_type=entity.entity_type,
                entity_display_id=entity.entity_id,
                anomaly_score=0.0,
                investigation_score=0.0,
                priority="LOW",
                rank=None,
                feature_deviations=[],
                risk_indicators=[],
                explanations=["No ML anomaly run has been completed for this entity."],
                feature_snapshot={},
                ml_run=self._map_ml_run_response(latest_run) if latest_run else None,
            )

        # Calculate feature deviations against case baseline
        _, _, _, case_baselines = self.feature_extractor.extract_case_features(db, case_id)
        feat_snapshot = score_rec.feature_snapshot_json or {}
        deviations: list[FeatureDeviationItem] = []

        for fn, val in feat_snapshot.items():
            base = case_baselines.get(fn, 0.0)
            label = FEATURE_LABELS.get(fn, fn)
            dev_pct = ((val - base) / (base + 1e-6)) * 100.0 if base > 0 else (100.0 if val > 0 else 0.0)
            if val > base:
                exp = f"{label} is {dev_pct:.1f}% above case baseline."
            else:
                exp = f"{label} is aligned with case baseline."

            deviations.append(
                FeatureDeviationItem(
                    feature=fn,
                    label=label,
                    observed_value=round(val, 2),
                    case_baseline=round(base, 2),
                    deviation_percent=round(dev_pct, 1),
                    explanation=exp,
                )
            )

        # Parse indicators
        inds = [RiskIndicatorItem(**ind) for ind in (score_rec.indicators_json or [])]

        return EntityAnomalyDetailResponse(
            entity_id=entity.id,
            canonical_name=entity.canonical_name,
            entity_type=entity.entity_type,
            entity_display_id=entity.entity_id,
            anomaly_score=score_rec.anomaly_score,
            investigation_score=score_rec.investigation_score,
            priority=score_rec.priority,
            rank=rank,
            feature_deviations=deviations,
            risk_indicators=inds,
            explanations=score_rec.explanations_json or [],
            feature_snapshot=feat_snapshot,
            ml_run=self._map_ml_run_response(latest_run),
        )

    def _map_ml_run_response(self, run: MLRun) -> MLRunResponse:
        return MLRunResponse(
            id=run.id,
            case_id=run.case_id,
            model_name=run.model_name,
            model_version=run.model_version,
            algorithm=run.algorithm,
            parameters=run.parameters_json or {},
            feature_names=run.feature_names_json or [],
            entity_count=run.entity_count,
            status=run.status,
            error_message=run.error_message,
            created_by_id=run.created_by_id,
            created_at=run.created_at,
            completed_at=run.completed_at,
        )

    def _map_anomaly_score_item(self, db: SQLAlchemySession, score: AnomalyScore) -> AnomalyScoreItem:
        entity = db.query(CanonicalEntity).filter(CanonicalEntity.id == score.entity_id).first()
        canonical_name = entity.canonical_name if entity else "Unknown Entity"
        entity_type = entity.entity_type if entity else "UNKNOWN"
        display_id = entity.entity_id if entity else f"ENT-{str(score.entity_id)[:4]}"

        inds = [RiskIndicatorItem(**ind) for ind in (score.indicators_json or [])]

        return AnomalyScoreItem(
            id=score.id,
            ml_run_id=score.ml_run_id,
            case_id=score.case_id,
            entity_id=score.entity_id,
            canonical_name=canonical_name,
            entity_type=entity_type,
            entity_display_id=display_id,
            anomaly_score=score.anomaly_score,
            investigation_score=score.investigation_score,
            priority=score.priority,
            raw_score=score.raw_score,
            feature_snapshot=score.feature_snapshot_json or {},
            explanations=score.explanations_json or [],
            indicators=inds,
            created_at=score.created_at,
        )
