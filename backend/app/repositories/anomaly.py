import datetime
from typing import Any
import uuid

from sqlalchemy import desc
from sqlalchemy.orm import Session as SQLAlchemySession

from app.models.anomaly import AnomalyScore, MLRun, MLRunStatus


class AnomalyRepository:
    """Repository handling persistence for ML runs and anomaly scores."""

    def create_ml_run(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        created_by_id: uuid.UUID,
        parameters: dict[str, Any],
        feature_names: list[str],
        model_name: str = "entity_anomaly_detector",
        model_version: str = "1.0",
        algorithm: str = "IsolationForest",
    ) -> MLRun:
        ml_run = MLRun(
            id=uuid.uuid4(),
            case_id=case_id,
            model_name=model_name,
            model_version=model_version,
            algorithm=algorithm,
            parameters_json=parameters,
            feature_names_json=feature_names,
            entity_count=0,
            status=MLRunStatus.PENDING.value,
            created_by_id=created_by_id,
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(ml_run)
        db.commit()
        db.refresh(ml_run)
        return ml_run

    def mark_run_completed(
        self, db: SQLAlchemySession, ml_run: MLRun, entity_count: int
    ) -> MLRun:
        ml_run.status = MLRunStatus.COMPLETED.value
        ml_run.entity_count = entity_count
        ml_run.completed_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(ml_run)
        return ml_run

    def mark_run_insufficient_data(
        self, db: SQLAlchemySession, ml_run: MLRun, entity_count: int, message: str
    ) -> MLRun:
        ml_run.status = MLRunStatus.INSUFFICIENT_DATA.value
        ml_run.entity_count = entity_count
        ml_run.error_message = message
        ml_run.completed_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(ml_run)
        return ml_run

    def mark_run_failed(
        self, db: SQLAlchemySession, ml_run: MLRun, error_message: str
    ) -> MLRun:
        ml_run.status = MLRunStatus.FAILED.value
        ml_run.error_message = error_message
        ml_run.completed_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(ml_run)
        return ml_run

    def save_anomaly_scores(
        self, db: SQLAlchemySession, scores: list[AnomalyScore]
    ) -> list[AnomalyScore]:
        db.add_all(scores)
        db.commit()
        return scores

    def get_latest_ml_run(self, db: SQLAlchemySession, case_id: uuid.UUID) -> MLRun | None:
        return (
            db.query(MLRun)
            .filter(MLRun.case_id == case_id)
            .order_by(desc(MLRun.created_at))
            .first()
        )

    def get_ml_runs_for_case(self, db: SQLAlchemySession, case_id: uuid.UUID) -> list[MLRun]:
        return (
            db.query(MLRun)
            .filter(MLRun.case_id == case_id)
            .order_by(desc(MLRun.created_at))
            .all()
        )

    def get_anomaly_scores_for_run(
        self,
        db: SQLAlchemySession,
        ml_run_id: uuid.UUID,
        min_priority: str | None = None,
        top_n: int = 100,
    ) -> list[AnomalyScore]:
        query = db.query(AnomalyScore).filter(AnomalyScore.ml_run_id == ml_run_id)

        if min_priority:
            min_p_upper = min_priority.upper()
            if min_p_upper == "VERY_HIGH":
                query = query.filter(AnomalyScore.priority == "VERY_HIGH")
            elif min_p_upper == "HIGH":
                query = query.filter(AnomalyScore.priority.in_(["HIGH", "VERY_HIGH"]))
            elif min_p_upper == "MODERATE":
                query = query.filter(AnomalyScore.priority.in_(["MODERATE", "HIGH", "VERY_HIGH"]))

        return query.order_by(desc(AnomalyScore.investigation_score)).limit(top_n).all()
