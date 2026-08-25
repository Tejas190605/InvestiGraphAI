from datetime import datetime, timezone
import difflib
import re
import uuid
from typing import Any, Tuple
from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session, joinedload

from app.core.errors import ApplicationError
from app.models.auth import User
from app.models.case import Case, CaseMember
from app.repositories.case import CaseRepository
from app.models.entity import (
    CandidateStatus,
    CanonicalEntity,
    EntityAlias,
    EntityCandidate,
    EntityIdentifier,
    EntityStatus,
    MatchType,
)
from app.models.evidence import EvidenceRecord, EvidenceType
from app.services.entity_normalization import (
    normalize_device,
    normalize_email,
    normalize_ip,
    normalize_name,
    normalize_phone,
    normalize_wallet,
)


class EntityResolutionService:
    def __init__(self, session: Session):
        self.session = session
        self.case_repo = CaseRepository(session)

    def _verify_case_access(self, user: User, case_identifier: str | uuid.UUID) -> Case:
        """Enforce case-level authorization (IDOR protection)."""
        case = self.case_repo.find_by_identifier(case_identifier)
        if not case:
            raise ApplicationError("NOT_FOUND", "Case not found", 404)

        user_roles = {r.name for r in user.roles}
        if "ADMIN" in user_roles:
            return case

        membership = self.session.execute(
            select(CaseMember).where(
                CaseMember.case_id == case.id, CaseMember.user_id == user.id
            )
        ).scalar_one_or_none()

        if not membership and case.created_by_id != user.id:
            raise ApplicationError("FORBIDDEN", "Access denied to this investigation case", 403)

        return case

    def run_resolution(self, user: User, case_id_str: str) -> dict[str, Any]:
        """Orchestrate Phase 5 Entity Resolution pipeline for a case."""
        case = self._verify_case_access(user, case_id_str)
        case_id = case.id

        # 1. Fetch all normalized evidence records for case
        records = self.session.scalars(
            select(EvidenceRecord).where(EvidenceRecord.case_id == case_id)
        ).all()

        if not records:
            return {
                "entities_created": 0,
                "candidates_created": 0,
                "auto_resolved": 0,
                "message": "No evidence records available for entity resolution.",
            }

        # Clear previous unresolved auto-generated entities/candidates for clean re-run if needed,
        # but preserve analyst reviewed ones!
        existing_entities = self.session.scalars(
            select(CanonicalEntity).where(CanonicalEntity.case_id == case_id)
        ).all()

        # Build entity map by normalized identifier for deterministic grouping
        # Map: (identifier_type, normalized_value) -> CanonicalEntity
        norm_map: dict[Tuple[str, str], CanonicalEntity] = {}
        entity_counter = len(existing_entities) + 1

        created_entities: list[CanonicalEntity] = []
        created_identifiers: list[EntityIdentifier] = []
        created_aliases: list[EntityAlias] = []

        # Load existing identifiers into norm_map
        for ent in existing_entities:
            for ident in ent.identifiers:
                norm_map[(ident.identifier_type, ident.normalized_value)] = ent

        for rec in records:
            # Process primary entity and target entity from record
            items_to_process = [
                (rec.entity, rec.entity_type),
                (rec.target, rec.target_type),
            ]

            for raw_val, raw_type in items_to_process:
                if not raw_val or raw_val.upper() in ("UNKNOWN", "N/A", "NONE"):
                    continue

                norm_val, ident_type = self._normalize_value_and_type(raw_val, raw_type)
                if not norm_val:
                    continue

                key = (ident_type, norm_val)
                entity_obj = norm_map.get(key)

                if not entity_obj:
                    # Create new canonical entity
                    entity_human_id = f"ENT-{entity_counter:04d}"
                    entity_counter += 1

                    canonical_name = raw_val.strip()
                    entity_obj = CanonicalEntity(
                        case_id=case_id,
                        entity_id=entity_human_id,
                        entity_type=ident_type,
                        canonical_name=canonical_name,
                        status=EntityStatus.UNRESOLVED.value,
                        confidence=rec.confidence,
                        metadata_json={"source_type": rec.source_type},
                    )
                    self.session.add(entity_obj)
                    self.session.flush()

                    norm_map[key] = entity_obj
                    created_entities.append(entity_obj)

                # Add Identifier record if not already present
                existing_ident = self.session.scalar(
                    select(EntityIdentifier).where(
                        EntityIdentifier.entity_id == entity_obj.id,
                        EntityIdentifier.source_record_id == rec.id,
                        EntityIdentifier.normalized_value == norm_val,
                    )
                )
                if not existing_ident:
                    ident_record = EntityIdentifier(
                        entity_id=entity_obj.id,
                        case_id=case_id,
                        identifier_type=ident_type,
                        normalized_value=norm_val,
                        original_value=raw_val.strip(),
                        source_evidence_id=rec.evidence_id,
                        source_record_id=rec.id,
                        confidence=rec.confidence,
                    )
                    self.session.add(ident_record)
                    created_identifiers.append(ident_record)

                # Add Alias if string variation exists
                if ident_type in (EvidenceType.PERSON.value, EvidenceType.SOCIAL_ACCOUNT.value):
                    alias_name = raw_val.strip()
                    existing_alias = self.session.scalar(
                        select(EntityAlias).where(
                            EntityAlias.entity_id == entity_obj.id,
                            EntityAlias.alias_name == alias_name,
                        )
                    )
                    if not existing_alias:
                        alias_record = EntityAlias(
                            entity_id=entity_obj.id,
                            case_id=case_id,
                            alias_name=alias_name,
                            source_evidence_id=rec.evidence_id,
                            source_record_id=rec.id,
                            confidence=rec.confidence,
                        )
                        self.session.add(alias_record)
                        created_aliases.append(alias_record)

        self.session.flush()

        # 2. Candidate Generation & Match Scoring
        candidates_created = 0
        auto_resolved = 0

        all_entities = self.session.scalars(
            select(CanonicalEntity)
            .options(joinedload(CanonicalEntity.identifiers), joinedload(CanonicalEntity.aliases))
            .where(CanonicalEntity.case_id == case_id)
        ).unique().all()

        for i in range(len(all_entities)):
            for j in range(i + 1, len(all_entities)):
                e1 = all_entities[i]
                e2 = all_entities[j]

                # Check for existing candidate
                existing_candidate = self.session.scalar(
                    select(EntityCandidate).where(
                        EntityCandidate.case_id == case_id,
                        or_(
                            (EntityCandidate.source_entity_id == e1.id) & (EntityCandidate.target_entity_id == e2.id),
                            (EntityCandidate.source_entity_id == e2.id) & (EntityCandidate.target_entity_id == e1.id),
                        )
                    )
                )
                if existing_candidate:
                    continue

                # Run Match Evaluation
                match_result = self._evaluate_match(e1, e2)
                if match_result:
                    match_type, confidence, status, explanation, ev_count = match_result
                    candidate = EntityCandidate(
                        case_id=case_id,
                        source_entity_id=e1.id,
                        target_entity_id=e2.id,
                        match_type=match_type,
                        confidence=confidence,
                        status=status,
                        explanation=explanation,
                        evidence_count=ev_count,
                    )
                    self.session.add(candidate)
                    candidates_created += 1

                    if status == CandidateStatus.CONFIRMED.value:
                        auto_resolved += 1
                        e1.status = EntityStatus.CANDIDATE.value
                        e2.status = EntityStatus.CANDIDATE.value

        self.session.commit()

        return {
            "entities_created": len(created_entities),
            "candidates_created": candidates_created,
            "auto_resolved": auto_resolved,
            "message": f"Successfully extracted entities and generated {candidates_created} candidate matches.",
        }

    def _normalize_value_and_type(self, raw_val: str, raw_type: str) -> Tuple[str, str]:
        val = raw_val.strip()
        t = raw_type.upper()

        if t == EvidenceType.PHONE.value or ("phone" in t.lower() or val.startswith("+") or val.isdigit()):
            norm, _ = normalize_phone(val)
            return norm, EvidenceType.PHONE.value

        if t == EvidenceType.EMAIL.value or "@" in val:
            return normalize_email(val), EvidenceType.EMAIL.value

        if t == EvidenceType.IP.value or re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", val):
            return normalize_ip(val), EvidenceType.IP.value

        if t == EvidenceType.WALLET.value or val.startswith("0x") or len(val) >= 26:
            return normalize_wallet(val), EvidenceType.WALLET.value

        if t == EvidenceType.DEVICE.value:
            return normalize_device(val), EvidenceType.DEVICE.value

        return normalize_name(val), t

    def _evaluate_match(
        self, e1: CanonicalEntity, e2: CanonicalEntity
    ) -> Tuple[str, float, str, str, int] | None:
        """Evaluate deterministic exact and fuzzy match features between two entities.
        Returns (match_type, confidence, status, explanation, evidence_count) or None.
        """
        # Conservative Over-merge Prevention Rule:
        # Do NOT merge two PERSON entities just because they share an IP or LOCATION
        if e1.entity_type == EvidenceType.PERSON.value and e2.entity_type == EvidenceType.PERSON.value:
            # Check for direct high-confidence identifier match (phone, email, wallet, device)
            idents1 = { (i.identifier_type, i.normalized_value) for i in e1.identifiers if i.identifier_type not in (EvidenceType.IP.value, EvidenceType.LOCATION.value) }
            idents2 = { (i.identifier_type, i.normalized_value) for i in e2.identifiers if i.identifier_type not in (EvidenceType.IP.value, EvidenceType.LOCATION.value) }
            shared_idents = idents1.intersection(idents2)

            if shared_idents:
                shared_type, shared_val = next(iter(shared_idents))
                ev_count = len({i.source_evidence_id for i in e1.identifiers if i.normalized_value == shared_val} |
                               {i.source_evidence_id for i in e2.identifiers if i.normalized_value == shared_val})
                
                score = 1.0 if shared_type in (EvidenceType.PHONE.value, EvidenceType.EMAIL.value, EvidenceType.WALLET.value, EvidenceType.DEVICE.value) else 0.95
                explanation = f"Exact normalized {shared_type} match: '{shared_val}' observed across evidence sources."
                status = CandidateStatus.CONFIRMED.value if score >= 0.95 else CandidateStatus.REVIEW_REQUIRED.value
                return MatchType.NORMALIZED_EXACT.value, score, status, explanation, ev_count

            # Fuzzy name match check for PERSON
            name_score = difflib.SequenceMatcher(None, e1.canonical_name.lower(), e2.canonical_name.lower()).ratio()
            if name_score >= 0.90:
                score = round(name_score, 2)
                explanation = f"High name similarity ratio ({score:.2f}) between '{e1.canonical_name}' and '{e2.canonical_name}'."
                return MatchType.FUZZY.value, score, CandidateStatus.REVIEW_REQUIRED.value, explanation, 1
            elif 0.75 <= name_score < 0.90:
                score = round(name_score, 2)
                explanation = f"Moderate name similarity ratio ({score:.2f}) between '{e1.canonical_name}' and '{e2.canonical_name}'."
                return MatchType.FUZZY.value, score, CandidateStatus.REVIEW_REQUIRED.value, explanation, 1
            
            return None

        # General Entity Types Matching
        idents1 = { (i.identifier_type, i.normalized_value) for i in e1.identifiers }
        idents2 = { (i.identifier_type, i.normalized_value) for i in e2.identifiers }
        shared = idents1.intersection(idents2)

        if shared:
            shared_type, shared_val = next(iter(shared))
            ev_count = len({i.source_evidence_id for i in e1.identifiers if i.normalized_value == shared_val} |
                           {i.source_evidence_id for i in e2.identifiers if i.normalized_value == shared_val})

            score = 1.0
            explanation = f"Both entities share normalized {shared_type} identifier '{shared_val}'."
            return MatchType.EXACT.value, score, CandidateStatus.CONFIRMED.value, explanation, ev_count

        # Name / Alias fuzzy match
        name_score = difflib.SequenceMatcher(None, e1.canonical_name.lower(), e2.canonical_name.lower()).ratio()
        if name_score >= 0.85:
            score = round(name_score, 2)
            status = CandidateStatus.CONFIRMED.value if score >= 0.92 else CandidateStatus.REVIEW_REQUIRED.value
            explanation = f"Fuzzy similarity score {score:.2f} between '{e1.canonical_name}' and '{e2.canonical_name}'."
            return MatchType.FUZZY.value, score, status, explanation, 1

        return None

    def list_entities(
        self,
        user: User,
        case_id_str: str,
        entity_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
        min_confidence: float | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        case = self._verify_case_access(user, case_id_str)
        case_id = case.id

        query = select(CanonicalEntity).options(
            joinedload(CanonicalEntity.identifiers),
            joinedload(CanonicalEntity.aliases),
        ).where(CanonicalEntity.case_id == case_id)

        if entity_type:
            query = query.where(CanonicalEntity.entity_type == entity_type.upper())
        if status:
            query = query.where(CanonicalEntity.status == status.upper())
        if min_confidence is not None:
            query = query.where(CanonicalEntity.confidence >= min_confidence)
        if search:
            search_pattern = f"%{search.strip()}%"
            query = query.where(
                or_(
                    CanonicalEntity.canonical_name.ilike(search_pattern),
                    CanonicalEntity.entity_id.ilike(search_pattern),
                )
            )

        total = self.session.scalar(select(func.count()).select_from(query.subquery())) or 0

        items = self.session.scalars(
            query.order_by(CanonicalEntity.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).unique().all()

        pages = (total + page_size - 1) // page_size if page_size > 0 else 0

        # Map to response format
        formatted_items = []
        for ent in items:
            ev_count = len({i.source_evidence_id for i in ent.identifiers})
            formatted_items.append({
                "id": ent.id,
                "case_id": ent.case_id,
                "entity_id": ent.entity_id,
                "entity_type": ent.entity_type,
                "canonical_name": ent.canonical_name,
                "status": ent.status,
                "confidence": ent.confidence,
                "metadata_json": ent.metadata_json,
                "created_at": ent.created_at,
                "updated_at": ent.updated_at,
                "identifiers": [
                    {
                        "id": i.id,
                        "entity_id": i.entity_id,
                        "case_id": i.case_id,
                        "identifier_type": i.identifier_type,
                        "normalized_value": i.normalized_value,
                        "original_value": i.original_value,
                        "source_evidence_id": i.source_evidence_id,
                        "source_record_id": i.source_record_id,
                        "confidence": i.confidence,
                        "created_at": i.created_at,
                    }
                    for i in ent.identifiers
                ],
                "aliases": [
                    {
                        "id": a.id,
                        "entity_id": a.entity_id,
                        "case_id": a.case_id,
                        "alias_name": a.alias_name,
                        "source_evidence_id": a.source_evidence_id,
                        "source_record_id": a.source_record_id,
                        "confidence": a.confidence,
                        "created_at": a.created_at,
                    }
                    for a in ent.aliases
                ],
                "evidence_count": ev_count,
            })

        return {
            "items": formatted_items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }

    def get_entity(self, user: User, case_id_str: str, entity_id_str: str) -> dict[str, Any]:
        case = self._verify_case_access(user, case_id_str)
        case_id = case.id

        try:
            entity_uuid = uuid.UUID(entity_id_str)
            query = select(CanonicalEntity).where(
                CanonicalEntity.case_id == case_id, CanonicalEntity.id == entity_uuid
            )
        except ValueError:
            query = select(CanonicalEntity).where(
                CanonicalEntity.case_id == case_id, CanonicalEntity.entity_id == entity_id_str
            )

        ent = self.session.scalars(
            query.options(
                joinedload(CanonicalEntity.identifiers),
                joinedload(CanonicalEntity.aliases),
            )
        ).unique().first()

        if not ent:
            raise ApplicationError("NOT_FOUND", "Entity not found", 404)

        ev_count = len({i.source_evidence_id for i in ent.identifiers})
        return {
            "id": ent.id,
            "case_id": ent.case_id,
            "entity_id": ent.entity_id,
            "entity_type": ent.entity_type,
            "canonical_name": ent.canonical_name,
            "status": ent.status,
            "confidence": ent.confidence,
            "metadata_json": ent.metadata_json,
            "created_at": ent.created_at,
            "updated_at": ent.updated_at,
            "identifiers": [
                {
                    "id": i.id,
                    "entity_id": i.entity_id,
                    "case_id": i.case_id,
                    "identifier_type": i.identifier_type,
                    "normalized_value": i.normalized_value,
                    "original_value": i.original_value,
                    "source_evidence_id": i.source_evidence_id,
                    "source_record_id": i.source_record_id,
                    "confidence": i.confidence,
                    "created_at": i.created_at,
                }
                for i in ent.identifiers
            ],
            "aliases": [
                {
                    "id": a.id,
                    "entity_id": a.entity_id,
                    "case_id": a.case_id,
                    "alias_name": a.alias_name,
                    "source_evidence_id": a.source_evidence_id,
                    "source_record_id": a.source_record_id,
                    "confidence": a.confidence,
                    "created_at": a.created_at,
                }
                for a in ent.aliases
            ],
            "evidence_count": ev_count,
        }

    def list_candidates(
        self,
        user: User,
        case_id_str: str,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        case = self._verify_case_access(user, case_id_str)
        case_id = case.id

        query = select(EntityCandidate).options(
            joinedload(EntityCandidate.source_entity),
            joinedload(EntityCandidate.target_entity),
            joinedload(EntityCandidate.reviewer),
        ).where(EntityCandidate.case_id == case_id)

        if status:
            query = query.where(EntityCandidate.status == status.upper())

        total = self.session.scalar(select(func.count()).select_from(query.subquery())) or 0

        items = self.session.scalars(
            query.order_by(EntityCandidate.confidence.desc(), EntityCandidate.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).unique().all()

        pages = (total + page_size - 1) // page_size if page_size > 0 else 0

        formatted_items = []
        for cand in items:
            formatted_items.append({
                "id": cand.id,
                "case_id": cand.case_id,
                "source_entity_id": cand.source_entity_id,
                "target_entity_id": cand.target_entity_id,
                "source_entity": {
                    "id": cand.source_entity.id,
                    "case_id": cand.source_entity.case_id,
                    "entity_id": cand.source_entity.entity_id,
                    "entity_type": cand.source_entity.entity_type,
                    "canonical_name": cand.source_entity.canonical_name,
                    "status": cand.source_entity.status,
                    "confidence": cand.source_entity.confidence,
                },
                "target_entity": {
                    "id": cand.target_entity.id,
                    "case_id": cand.target_entity.case_id,
                    "entity_id": cand.target_entity.entity_id,
                    "entity_type": cand.target_entity.entity_type,
                    "canonical_name": cand.target_entity.canonical_name,
                    "status": cand.target_entity.status,
                    "confidence": cand.target_entity.confidence,
                },
                "match_type": cand.match_type,
                "confidence": cand.confidence,
                "status": cand.status,
                "explanation": cand.explanation,
                "evidence_count": cand.evidence_count,
                "created_at": cand.created_at,
                "reviewed_at": cand.reviewed_at,
                "reviewed_by_id": cand.reviewed_by_id,
                "reviewer_username": cand.reviewer.username if cand.reviewer else None,
            })

        return {
            "items": formatted_items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }

    def get_candidate(self, user: User, candidate_id_str: str) -> dict[str, Any]:
        candidate_id = uuid.UUID(candidate_id_str)
        cand = self.session.scalars(
            select(EntityCandidate)
            .options(
                joinedload(EntityCandidate.source_entity),
                joinedload(EntityCandidate.target_entity),
                joinedload(EntityCandidate.reviewer),
            )
            .where(EntityCandidate.id == candidate_id)
        ).first()

        if not cand:
            raise ApplicationError("NOT_FOUND", "Candidate match record not found", 404)

        self._verify_case_access(user, cand.case_id)

        return {
            "id": cand.id,
            "case_id": cand.case_id,
            "source_entity_id": cand.source_entity_id,
            "target_entity_id": cand.target_entity_id,
            "source_entity": {
                "id": cand.source_entity.id,
                "case_id": cand.source_entity.case_id,
                "entity_id": cand.source_entity.entity_id,
                "entity_type": cand.source_entity.entity_type,
                "canonical_name": cand.source_entity.canonical_name,
                "status": cand.source_entity.status,
                "confidence": cand.source_entity.confidence,
            },
            "target_entity": {
                "id": cand.target_entity.id,
                "case_id": cand.target_entity.case_id,
                "entity_id": cand.target_entity.entity_id,
                "entity_type": cand.target_entity.entity_type,
                "canonical_name": cand.target_entity.canonical_name,
                "status": cand.target_entity.status,
                "confidence": cand.target_entity.confidence,
            },
            "match_type": cand.match_type,
            "confidence": cand.confidence,
            "status": cand.status,
            "explanation": cand.explanation,
            "evidence_count": cand.evidence_count,
            "created_at": cand.created_at,
            "reviewed_at": cand.reviewed_at,
            "reviewed_by_id": cand.reviewed_by_id,
            "reviewer_username": cand.reviewer.username if cand.reviewer else None,
        }

    def review_candidate(
        self,
        user: User,
        candidate_id_str: str,
        status_str: str,
    ) -> dict[str, Any]:
        """Update candidate match status (CONFIRMED or REJECTED) by analyst/admin."""
        # Viewer role check: VIEWER is read-only!
        user_roles = {r.name for r in user.roles}
        if not bool(user_roles & {"ADMIN", "ANALYST"}):
            raise ApplicationError("FORBIDDEN", "Analyst or Admin privileges required to resolve candidate matches", 403)

        candidate_id = uuid.UUID(candidate_id_str)
        candidate = self.session.scalars(
            select(EntityCandidate)
            .options(
                joinedload(EntityCandidate.source_entity),
                joinedload(EntityCandidate.target_entity),
                joinedload(EntityCandidate.reviewer),
            )
            .where(EntityCandidate.id == candidate_id)
        ).first()

        if not candidate:
            raise ApplicationError("NOT_FOUND", "Candidate match record not found", 404)

        self._verify_case_access(user, candidate.case_id)

        new_status = status_str.upper()
        if new_status not in (CandidateStatus.CONFIRMED.value, CandidateStatus.REJECTED.value):
            raise ApplicationError("INVALID_STATUS", "Invalid review status. Must be CONFIRMED or REJECTED.", 400)

        candidate.status = new_status
        candidate.reviewed_at = datetime.now(timezone.utc)
        candidate.reviewed_by_id = user.id

        if new_status == CandidateStatus.CONFIRMED.value:
            candidate.source_entity.status = EntityStatus.CONFIRMED.value
            candidate.target_entity.status = EntityStatus.CONFIRMED.value
        else:
            candidate.source_entity.status = EntityStatus.UNRESOLVED.value
            candidate.target_entity.status = EntityStatus.UNRESOLVED.value

        self.session.commit()

        return {
            "id": candidate.id,
            "case_id": candidate.case_id,
            "source_entity_id": candidate.source_entity_id,
            "target_entity_id": candidate.target_entity_id,
            "source_entity": {
                "id": candidate.source_entity.id,
                "case_id": candidate.source_entity.case_id,
                "entity_id": candidate.source_entity.entity_id,
                "entity_type": candidate.source_entity.entity_type,
                "canonical_name": candidate.source_entity.canonical_name,
                "status": candidate.source_entity.status,
                "confidence": candidate.source_entity.confidence,
            },
            "target_entity": {
                "id": candidate.target_entity.id,
                "case_id": candidate.target_entity.case_id,
                "entity_id": candidate.target_entity.entity_id,
                "entity_type": candidate.target_entity.entity_type,
                "canonical_name": candidate.target_entity.canonical_name,
                "status": candidate.target_entity.status,
                "confidence": candidate.target_entity.confidence,
            },
            "match_type": candidate.match_type,
            "confidence": candidate.confidence,
            "status": candidate.status,
            "explanation": candidate.explanation,
            "evidence_count": candidate.evidence_count,
            "created_at": candidate.created_at,
            "reviewed_at": candidate.reviewed_at,
            "reviewed_by_id": candidate.reviewed_by_id,
            "reviewer_username": user.username,
        }

    def merge_entities(
        self, user: User, case_id_str: str, primary_id_str: str, secondary_id_str: str
    ) -> dict[str, Any]:
        """Manually merge secondary entity into primary entity, retaining all identifiers & provenance."""
        user_roles = {r.name for r in user.roles}
        if not bool(user_roles & {"ADMIN", "ANALYST"}):
            raise ApplicationError("FORBIDDEN", "Analyst or Admin privileges required to merge entities", 403)

        case = self._verify_case_access(user, case_id_str)
        case_id = case.id

        primary = self.session.scalar(
            select(CanonicalEntity).where(CanonicalEntity.case_id == case_id, CanonicalEntity.id == uuid.UUID(primary_id_str))
        )
        secondary = self.session.scalar(
            select(CanonicalEntity).where(CanonicalEntity.case_id == case_id, CanonicalEntity.id == uuid.UUID(secondary_id_str))
        )

        if not primary or not secondary:
            raise ApplicationError("NOT_FOUND", "One or both target entities not found for merging", 404)

        # Re-link secondary entity identifiers to primary entity
        self.session.query(EntityIdentifier).filter(
            EntityIdentifier.entity_id == secondary.id
        ).update({"entity_id": primary.id}, synchronize_session=False)

        # Re-link secondary entity aliases to primary entity
        self.session.query(EntityAlias).filter(
            EntityAlias.entity_id == secondary.id
        ).update({"entity_id": primary.id}, synchronize_session=False)

        # Update status
        primary.status = EntityStatus.RESOLVED.value

        # Delete secondary entity record
        self.session.delete(secondary)
        self.session.commit()

        return self.get_entity(user, case_id_str, primary_id_str)

    def get_stats(self, user: User, case_id_str: str) -> dict[str, int]:
        case = self._verify_case_access(user, case_id_str)
        case_id = case.id

        total_entities = self.session.scalar(
            select(func.count(CanonicalEntity.id)).where(CanonicalEntity.case_id == case_id)
        ) or 0

        resolved_entities = self.session.scalar(
            select(func.count(CanonicalEntity.id)).where(
                CanonicalEntity.case_id == case_id,
                CanonicalEntity.status.in_([EntityStatus.RESOLVED.value, EntityStatus.CONFIRMED.value]),
            )
        ) or 0

        unresolved_entities = self.session.scalar(
            select(func.count(CanonicalEntity.id)).where(
                CanonicalEntity.case_id == case_id,
                CanonicalEntity.status == EntityStatus.UNRESOLVED.value,
            )
        ) or 0

        review_required = self.session.scalar(
            select(func.count(EntityCandidate.id)).where(
                EntityCandidate.case_id == case_id,
                EntityCandidate.status == CandidateStatus.REVIEW_REQUIRED.value,
            )
        ) or 0

        high_confidence_matches = self.session.scalar(
            select(func.count(EntityCandidate.id)).where(
                EntityCandidate.case_id == case_id,
                EntityCandidate.confidence >= 0.90,
            )
        ) or 0

        return {
            "total_entities": total_entities,
            "resolved_entities": resolved_entities,
            "unresolved_entities": unresolved_entities,
            "review_required": review_required,
            "high_confidence_matches": high_confidence_matches,
        }
