import datetime
import logging
import uuid
from typing import Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.anomaly import AnomalyScore, MLRun
from app.models.auth import Role, RoleName, User
from app.models.base import Base
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity, EntityCandidate
from app.models.evidence import Evidence, EvidenceRecord, SourceType
from app.models.findings import FindingSeverity, FindingStatus, FindingType, InvestigationFinding
from app.repositories.findings import FindingRepository
from app.services.finding_engine import FindingEngine
from app.services.passwords import hash_password

logger = logging.getLogger(__name__)

DEMO_CASE_NUMERIC_ID = "CASE-DEMO-001"


class DemoDataService:

    @staticmethod
    def get_or_create_demo_user(db: Session) -> User:
        user = db.scalar(select(User).where(User.username == "demo_investigator"))
        if not user:
            role = db.scalar(select(Role).where(Role.name == RoleName.ANALYST.value))
            if not role:
                role = Role(name=RoleName.ANALYST.value)
                db.add(role)
                db.flush()
            user = User(
                username="demo_investigator",
                email="demo@investigraph.local",
                password_hash=hash_password("DemoPassword123!"),
                is_active=True,
                roles=[role],
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        return user

    @classmethod
    def reset_demo_data(cls, db: Session) -> bool:
        Base.metadata.create_all(bind=db.get_bind())
        demo_case = db.scalar(select(Case).where(Case.case_id == DEMO_CASE_NUMERIC_ID))
        if demo_case:
            db.query(EvidenceRecord).filter(EvidenceRecord.case_id == demo_case.id).delete(synchronize_session=False)
            db.query(Evidence).filter(Evidence.case_id == demo_case.id).delete(synchronize_session=False)
            db.query(EntityCandidate).filter(EntityCandidate.case_id == demo_case.id).delete(synchronize_session=False)
            db.query(CanonicalEntity).filter(CanonicalEntity.case_id == demo_case.id).delete(synchronize_session=False)
            db.query(InvestigationFinding).filter(InvestigationFinding.case_id == demo_case.id).delete(synchronize_session=False)
            db.query(MLRun).filter(MLRun.case_id == demo_case.id).delete(synchronize_session=False)
            db.query(CaseMember).filter(CaseMember.case_id == demo_case.id).delete(synchronize_session=False)
            db.delete(demo_case)
            db.commit()
            logger.info(f"Demo case {DEMO_CASE_NUMERIC_ID} reset successfully.")
            return True
        return False

    @classmethod
    def create_demo_case(cls, db: Session) -> Tuple[Case, int]:
        cls.reset_demo_data(db)
        user = cls.get_or_create_demo_user(db)

        case = Case(
            id=uuid.uuid4(),
            case_id=DEMO_CASE_NUMERIC_ID,
            name="Operation Synthetic Nexus (DEMO)",
            description="Synthetic demonstration case featuring multi-source evidence, entity resolution, graph relationships, anomaly signals, and findings.",
            investigation_type="FINANCIAL",
            priority="HIGH",
            status=CaseStatus.ACTIVE.value,
            created_by_id=user.id,
        )
        db.add(case)
        db.commit()

        member = CaseMember(case_id=case.id, user_id=user.id, role=CaseMemberRole.LEAD.value)
        db.add(member)
        db.commit()

        # Ingest Synthetic Evidence Records
        evd = Evidence(
            id=uuid.uuid4(),
            case_id=case.id,
            evidence_id="EVD-DEMO-01",
            filename="synthetic_transactions_cdr.csv",
            storage_path="/tmp/synthetic_transactions_cdr.csv",
            source_type=SourceType.TRANSACTION.value,
            evidence_type="CSV",
            record_count=5,
            file_hash="11223344556677889900aabbccddeeff11223344556677889900aabbccddeeff",
            processing_status="PROCESSED",
            uploaded_by_id=user.id,
        )
        db.add(evd)
        db.commit()

        now = datetime.datetime.now(datetime.timezone.utc)
        records = [
            EvidenceRecord(
                id=uuid.uuid4(),
                evidence_id=evd.id,
                case_id=case.id,
                source="synthetic_transactions_cdr.csv",
                source_row=1,
                source_type=SourceType.TRANSACTION.value,
                entity="ACC-1001",
                entity_type="ACCOUNT",
                target="ACC-1002",
                target_type="ACCOUNT",
                relationship="TRANSFERRED_TO",
                confidence=1.0,
                timestamp=now - datetime.timedelta(minutes=30),
            ),
            EvidenceRecord(
                id=uuid.uuid4(),
                evidence_id=evd.id,
                case_id=case.id,
                source="synthetic_transactions_cdr.csv",
                source_row=2,
                source_type=SourceType.TRANSACTION.value,
                entity="ACC-1002",
                entity_type="ACCOUNT",
                target="ACC-1003",
                target_type="ACCOUNT",
                relationship="TRANSFERRED_TO",
                confidence=1.0,
                timestamp=now - datetime.timedelta(minutes=20),
            ),
            EvidenceRecord(
                id=uuid.uuid4(),
                evidence_id=evd.id,
                case_id=case.id,
                source="synthetic_transactions_cdr.csv",
                source_row=3,
                source_type=SourceType.CDR.value,
                entity="PHONE-555-0199",
                entity_type="PHONE",
                target="PHONE-555-0100",
                target_type="PHONE",
                relationship="CALLED",
                confidence=1.0,
                timestamp=now - datetime.timedelta(minutes=15),
            ),
            EvidenceRecord(
                id=uuid.uuid4(),
                evidence_id=evd.id,
                case_id=case.id,
                source="synthetic_transactions_cdr.csv",
                source_row=4,
                source_type=SourceType.DEVICE.value,
                entity="DEV-8821",
                entity_type="DEVICE",
                target="ACC-1001",
                target_type="ACCOUNT",
                relationship="LOGGED_INTO",
                confidence=1.0,
                timestamp=now - datetime.timedelta(minutes=10),
            ),
            EvidenceRecord(
                id=uuid.uuid4(),
                evidence_id=evd.id,
                case_id=case.id,
                source="synthetic_transactions_cdr.csv",
                source_row=5,
                source_type=SourceType.DEVICE.value,
                entity="DEV-8821",
                entity_type="DEVICE",
                target="ACC-1003",
                target_type="ACCOUNT",
                relationship="LOGGED_INTO",
                confidence=1.0,
                timestamp=now - datetime.timedelta(minutes=5),
            ),
        ]
        db.add_all(records)
        db.commit()

        # Ingest Synthetic Canonical Entities
        ent1 = CanonicalEntity(id=uuid.uuid4(), case_id=case.id, entity_id="ENT-DEMO-101", canonical_name="Alpha Account (ACC-1001)", entity_type="ACCOUNT", confidence=1.0)
        ent2 = CanonicalEntity(id=uuid.uuid4(), case_id=case.id, entity_id="ENT-DEMO-102", canonical_name="Beta Account (ACC-1002)", entity_type="ACCOUNT", confidence=1.0)
        ent3 = CanonicalEntity(id=uuid.uuid4(), case_id=case.id, entity_id="ENT-DEMO-103", canonical_name="Shared Device (DEV-8821)", entity_type="DEVICE", confidence=1.0)
        db.add_all([ent1, ent2, ent3])
        db.commit()

        # Ingest Entity Match Candidate
        cand = EntityCandidate(
            id=uuid.uuid4(),
            case_id=case.id,
            source_entity_id=ent1.id,
            target_entity_id=ent2.id,
            match_type="FUZZY",
            confidence=0.88,
            status="CANDIDATE",
            explanation="Shared device log in DEV-8821 within 10-minute window",
        )
        db.add(cand)
        db.commit()

        # Ingest Synthetic Anomaly ML Run & Scores
        ml_run = MLRun(
            id=uuid.uuid4(),
            case_id=case.id,
            model_name="IsolationForest",
            model_version="1.0",
            entity_count=3,
            status="COMPLETED",
            completed_at=now,
            created_by_id=user.id,
        )
        db.add(ml_run)
        db.commit()

        score = AnomalyScore(
            id=uuid.uuid4(),
            ml_run_id=ml_run.id,
            case_id=case.id,
            entity_id=ent1.id,
            anomaly_score=0.91,
            investigation_score=0.91,
            priority="HIGH",
            raw_score=-0.22,
            feature_snapshot_json={"transaction_velocity": 3.0, "shared_devices": 1.0},
            indicators_json=[
                {
                    "code": "HIGH_RAPID_VELOCITY",
                    "label": "Rapid Multi-Hop Transfer Sequence",
                    "severity": "HIGH",
                    "explanation": "Entity participated in chained account transfers within a 30-minute window.",
                    "feature": "transaction_velocity",
                    "value": 3.0,
                    "threshold": 2.0,
                }
            ],
            explanations_json=["Rapid multi-hop financial transfer within 30 minutes."],
        )
        db.add(score)
        db.commit()

        # Generate Findings
        engine = FindingEngine(Settings())
        findings = engine.generate_case_findings(db, case.id, user)

        logger.info(f"Created demo case {DEMO_CASE_NUMERIC_ID} with {len(findings)} findings.")
        return case, len(findings)
