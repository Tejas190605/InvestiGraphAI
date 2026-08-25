import datetime
import logging
from typing import Any
import uuid

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session as SQLAlchemySession

from app.core.config import Settings
from app.models.entity import CanonicalEntity, EntityAlias, EntityIdentifier
from app.models.evidence import EvidenceRecord
from app.services.graph_analytics import GraphAnalyticsService

logger = logging.getLogger(__name__)

FEATURE_NAMES = [
    "transaction_count",
    "total_amount",
    "mean_amount",
    "max_amount",
    "std_amount",
    "high_value_count",
    "high_value_ratio",
    "active_days",
    "transactions_per_day",
    "burst_24h_count",
    "in_degree",
    "out_degree",
    "total_degree",
    "pagerank",
    "betweenness",
]

FEATURE_LABELS = {
    "transaction_count": "Total Transaction Volume",
    "total_amount": "Total Value Transferred",
    "mean_amount": "Average Transaction Value",
    "max_amount": "Maximum Transaction Value",
    "std_amount": "Transaction Value Volatility",
    "high_value_count": "High-Value Transfer Count",
    "high_value_ratio": "High-Value Transfer Ratio",
    "active_days": "Active Days Count",
    "transactions_per_day": "Daily Transaction Rate",
    "burst_24h_count": "24-Hour Peak Burst Count",
    "in_degree": "Inbound Connections (In-Degree)",
    "out_degree": "Outbound Connections (Out-Degree)",
    "total_degree": "Total Connectivity (Degree)",
    "pagerank": "PageRank Structural Importance",
    "betweenness": "Betweenness Centrality Bridge Score",
}


class MLFeatureExtractor:
    """Service to extract explainable behavioral & graph features for case entities."""

    def __init__(self, settings: Settings, graph_analytics_service: GraphAnalyticsService | None = None) -> None:
        self.settings = settings
        self.graph_analytics = graph_analytics_service or GraphAnalyticsService(settings)

    def extract_case_features(
        self, db: SQLAlchemySession, case_id: uuid.UUID
    ) -> tuple[list[CanonicalEntity], np.ndarray, list[dict[str, Any]], dict[str, float]]:
        """
        Extract numerical feature vectors for all entities in a case.
        Returns:
            - entities: List of CanonicalEntity instances
            - feature_matrix: 2D numpy array of shape (N_entities, N_features)
            - entity_features_json: List of feature dicts per entity
            - case_baselines: Dict mapping feature_name -> mean value across case
        """
        entities = (
            db.query(CanonicalEntity)
            .filter(CanonicalEntity.case_id == case_id)
            .order_by(CanonicalEntity.created_at.asc())
            .all()
        )

        if not entities:
            return [], np.zeros((0, len(FEATURE_NAMES))), [], {}

        # Fetch graph analytics topology metrics
        pagerank_dict: dict[str, float] = {}
        betweenness_dict: dict[str, float] = {}
        degree_dict: dict[str, dict[str, int]] = {}

        try:
            pr_res = self.graph_analytics.get_pagerank(db, case_id, top_n=100)
            for item in pr_res:
                pagerank_dict[str(item.entity_id)] = item.score

            deg_res = self.graph_analytics.get_degree_centrality(db, case_id)
            for item in deg_res:
                degree_dict[str(item.entity_id)] = {
                    "in": item.in_degree,
                    "out": item.out_degree,
                    "total": item.total_degree,
                }

            bet_res = self.graph_analytics.get_betweenness_centrality(db, case_id, top_n=100)
            for item in bet_res:
                betweenness_dict[str(item.entity_id)] = item.score
        except Exception as err:
            logger.warning(f"Failed to query graph analytics features for case {case_id}: {err}")

        # Fetch evidence records associated with case entities
        # Collect identifiers & aliases per entity
        entity_feature_dicts: list[dict[str, Any]] = []

        for entity in entities:
            entity_id_str = str(entity.id)
            identifiers = (
                db.query(EntityIdentifier.normalized_value)
                .filter(EntityIdentifier.entity_id == entity.id)
                .all()
            )
            id_vals = {i[0].lower() for i in identifiers if i[0]}

            aliases = (
                db.query(EntityAlias.alias_name)
                .filter(EntityAlias.entity_id == entity.id)
                .all()
            )
            id_vals.update({a[0].lower() for a in aliases if a[0]})
            id_vals.add(entity.canonical_name.lower())
            if entity.entity_id:
                id_vals.add(entity.entity_id.lower())

            # Query matching evidence records
            records = (
                db.query(EvidenceRecord)
                .filter(EvidenceRecord.case_id == case_id)
                .all()
            )

            # Filter records involving entity
            matching_records: list[EvidenceRecord] = []
            for r in records:
                raw_text = f"{r.entity} {r.target} {r.source} {str(r.metadata_json)}".lower()
                if any(val in raw_text for val in id_vals):
                    matching_records.append(r)

            # Extract amounts and timestamps
            amounts: list[float] = []
            timestamps: list[datetime.datetime] = []

            for r in matching_records:
                payload = r.metadata_json or {}
                amt = payload.get("amount") or payload.get("value") or payload.get("transfer_amount")
                if amt is not None:
                    try:
                        amounts.append(float(amt))
                    except (ValueError, TypeError):
                        pass

                ts = r.timestamp
                if not ts and payload:
                    ts_str = payload.get("timestamp") or payload.get("time") or payload.get("date")
                    if ts_str:
                        try:
                            ts = datetime.datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
                        except Exception:
                            pass
                if ts:
                    timestamps.append(ts)

            tx_count = len(matching_records)
            tot_amt = float(sum(amounts)) if amounts else 0.0
            mean_amt = float(np.mean(amounts)) if amounts else 0.0
            max_amt = float(np.max(amounts)) if amounts else 0.0
            std_amt = float(np.std(amounts)) if len(amounts) > 1 else 0.0

            high_val_count = sum(1 for a in amounts if a >= 10000.0)
            high_val_ratio = float(high_val_count / tx_count) if tx_count > 0 else 0.0

            # Active days and rate
            if timestamps:
                timestamps.sort()
                unique_dates = {t.date() for t in timestamps}
                active_days = len(unique_dates)
                first_ts, last_ts = timestamps[0], timestamps[-1]
                duration_days = max(1.0, (last_ts - first_ts).total_seconds() / 86400.0)
                tx_per_day = float(tx_count / duration_days)

                # 24h peak burst
                max_burst = 1
                for i in range(len(timestamps)):
                    window_end = timestamps[i] + datetime.timedelta(hours=24)
                    burst = sum(1 for t in timestamps[i:] if t <= window_end)
                    if burst > max_burst:
                        max_burst = burst
                burst_24h = max_burst
            else:
                active_days = 1 if tx_count > 0 else 0
                tx_per_day = float(tx_count)
                burst_24h = tx_count

            # Graph metrics
            deg_info = degree_dict.get(entity_id_str, {"in": 0, "out": 0, "total": 0})
            in_deg = deg_info["in"]
            out_deg = deg_info["out"]
            tot_deg = deg_info["total"]
            pr_val = pagerank_dict.get(entity_id_str, 0.0)
            bet_val = betweenness_dict.get(entity_id_str, 0.0)

            feat_dict = {
                "transaction_count": float(tx_count),
                "total_amount": float(tot_amt),
                "mean_amount": float(mean_amt),
                "max_amount": float(max_amt),
                "std_amount": float(std_amt),
                "high_value_count": float(high_val_count),
                "high_value_ratio": float(high_val_ratio),
                "active_days": float(active_days),
                "transactions_per_day": float(tx_per_day),
                "burst_24h_count": float(burst_24h),
                "in_degree": float(in_deg),
                "out_degree": float(out_deg),
                "total_degree": float(tot_deg),
                "pagerank": float(pr_val),
                "betweenness": float(bet_val),
            }
            entity_feature_dicts.append(feat_dict)

        # Build feature matrix
        matrix_rows = []
        for fdict in entity_feature_dicts:
            row = [fdict[fn] for fn in FEATURE_NAMES]
            matrix_rows.append(row)

        feature_matrix = np.array(matrix_rows, dtype=np.float64)

        # Compute case baselines (means)
        case_baselines: dict[str, float] = {}
        if len(feature_matrix) > 0:
            for idx, fn in enumerate(FEATURE_NAMES):
                case_baselines[fn] = float(np.mean(feature_matrix[:, idx]))

        return entities, feature_matrix, entity_feature_dicts, case_baselines
