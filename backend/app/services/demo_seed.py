"""Deterministic synthetic 25-case investigation seeder for InvestiGraphAI public demo."""

from datetime import UTC, datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.case import Case, CaseMember, CaseMemberRole, CasePriority, CaseStatus
from app.models.entity import CanonicalEntity, EntityStatus

DEMO_CASE_SPECS = [
    # Group 1: Financial Anomaly Analysis (5)
    ("CASE-0042", "Operation ShadowLink", "FINANCIAL_CRIME", CasePriority.HIGH.value, "Synthetic financial-transfer and entity-linkage demonstration case."),
    ("CASE-0101", "Shell Vendor Invoice Loop", "FINANCIAL_CRIME", CasePriority.CRITICAL.value, "Circular invoice settlement across three synthetic shell vendors."),
    ("CASE-0102", "Split Wire Structuring Pattern", "FINANCIAL_CRIME", CasePriority.HIGH.value, "Sub-threshold split transfers routed through four clearing accounts."),
    ("CASE-0103", "Dormant Account Sudden Spike", "FINANCIAL_CRIME", CasePriority.MEDIUM.value, "Inactive ledger reactivated with rapid cross-border synthetic payouts."),
    ("CASE-0104", "Payroll Ghost Beneficiary Audit", "FINANCIAL_CRIME", CasePriority.HIGH.value, "Duplicate bank routing identifiers across fictional payroll disbursements."),
    # Group 2: Entity Resolution & Identity Matching (5)
    ("CASE-0105", "Fuzzy Alias Consolidation", "IDENTITY_RESOLUTION", CasePriority.MEDIUM.value, "Probabilistic matching of phonetic name variants and shared phone hash."),
    ("CASE-0106", "Shared Tax ID Multi-Entity", "IDENTITY_RESOLUTION", CasePriority.HIGH.value, "Three registered entities sharing one synthetic registration number."),
    ("CASE-0107", "Address Collision Cluster", "IDENTITY_RESOLUTION", CasePriority.MEDIUM.value, "Eight distinct corporate filings registered to one mail-drop suite."),
    ("CASE-0108", "Conflicting DOB Discrepancy", "IDENTITY_RESOLUTION", CasePriority.LOW.value, "Identity resolution across mismatched birth-year records."),
    ("CASE-0109", "Cross-Registry Director Merge", "IDENTITY_RESOLUTION", CasePriority.HIGH.value, "Merging director profiles across two synthetic corporate registries."),
    # Group 3: Relationship-Network Investigation (5)
    ("CASE-0110", "Hub-and-Spoke Broker Ring", "NETWORK_ANALYSIS", CasePriority.CRITICAL.value, "Central intermediary node connecting nine peripheral accounts."),
    ("CASE-0111", "Bipartite Escrow Intermediaries", "NETWORK_ANALYSIS", CasePriority.HIGH.value, "Two-layer escrow network linking suppliers and offshore holdings."),
    ("CASE-0112", "Isolated Peripheral Cluster", "NETWORK_ANALYSIS", CasePriority.LOW.value, "Disconnected 3-node sub-component for topology comparison."),
    ("CASE-0113", "Repeated Contact Call Graph", "NETWORK_ANALYSIS", CasePriority.MEDIUM.value, "High-frequency call-detail linkages preceding asset transfer."),
    ("CASE-0114", "Cross-Board Overlapping Directors", "NETWORK_ANALYSIS", CasePriority.HIGH.value, "Shared board seats linking competing procurement bidders."),
    # Group 4: Transaction-Pattern Analysis (5)
    ("CASE-0115", "Pass-Through Rapid Hopping", "TRANSACTION_PATTERN", CasePriority.CRITICAL.value, "Funds traversing four hops within 18 minutes of deposit."),
    ("CASE-0116", "Weekend Micro-Batching Burst", "TRANSACTION_PATTERN", CasePriority.MEDIUM.value, "Off-hours automated batch transfers outside business hours."),
    ("CASE-0117", "Round-Amount Settlement Chain", "TRANSACTION_PATTERN", CasePriority.HIGH.value, "Exact round-number ledger transfers across five counterparties."),
    ("CASE-0118", "FX Conversion Arbitrage Trail", "TRANSACTION_PATTERN", CasePriority.MEDIUM.value, "Multi-currency synthetic ledger hops with timing anomalies."),
    ("CASE-0119", "Reversal & Refund Anomaly", "TRANSACTION_PATTERN", CasePriority.LOW.value, "Repeated chargeback/refund cycle across linked merchant IDs."),
    # Group 5: Evidence, Chronology & Case-Linkage Analysis (5)
    ("CASE-0120", "Timeline Gap Reconstruction", "CHRONOLOGY_LINKAGE", CasePriority.HIGH.value, "Reconciling 14-hour timestamp offset across synthetic log exports."),
    ("CASE-0121", "Multi-Case Shared Counterparty", "CHRONOLOGY_LINKAGE", CasePriority.CRITICAL.value, "Bridge entity appearing across three separate regional cases."),
    ("CASE-0122", "Metadata Hash Provenance Audit", "CHRONOLOGY_LINKAGE", CasePriority.MEDIUM.value, "Validating SHA-256 chain of custody across synthetic exhibits."),
    ("CASE-0123", "Conflicting Witness Chronology", "CHRONOLOGY_LINKAGE", CasePriority.MEDIUM.value, "Comparing travel-log timestamps against gate-access records."),
    ("CASE-0124", "Archive Linkage Cold-Case Review", "CHRONOLOGY_LINKAGE", CasePriority.LOW.value, "Linking historical 2024 ledger extracts to active 2026 entities."),
]


def ensure_demo_cases(session: Session, demo_user: User) -> int:
    """Idempotently seed all 25 fictional investigation cases (125 entities, 150 relationships)."""
    existing_ids = set(session.scalars(select(Case.case_id)).all())
    seeded_count = 0

    # Insert CASE-0101..0124 first and CASE-0042 last so CASE-0042 appears first in default DESC listing
    ordered_specs = list(reversed(DEMO_CASE_SPECS))
    for idx, (case_code, title, inv_type, priority, desc) in enumerate(ordered_specs):
        case_obj = session.scalar(select(Case).where(Case.case_id == case_code))
        if case_obj is None:
            case_obj = Case(
                case_id=case_code,
                name=title,
                description=desc,
                investigation_type=inv_type,
                priority=priority,
                status=CaseStatus.ACTIVE.value,
                created_by_id=demo_user.id,
                created_at=datetime.now(UTC) + timedelta(seconds=idx),
            )
            session.add(case_obj)
            session.flush()
            session.add(CaseMember(case_id=case_obj.id, user_id=demo_user.id, role=CaseMemberRole.LEAD.value))
            seeded_count += 1
        elif case_code == "CASE-0042":
            case_obj.created_at = datetime.now(UTC) + timedelta(seconds=100)
        elif case_code not in existing_ids:
            seeded_count += 1

        # Ensure 5 synthetic entities & 6 relationships per case
        has_entities = session.scalar(select(CanonicalEntity).where(CanonicalEntity.case_id == case_obj.id))
        if has_entities is None:
            prefix = f"ENT-{idx + 1:03d}"
            e1 = f"{prefix}-01"
            e2 = f"{prefix}-02"
            e3 = f"{prefix}-03"
            e4 = f"{prefix}-04"
            e5 = f"{prefix}-05"
            session.add_all([
                CanonicalEntity(
                    case_id=case_obj.id,
                    entity_id=e1,
                    entity_type="PERSON",
                    canonical_name=f"Subject Alpha-{idx + 1:02d} (Synthetic)",
                    status=EntityStatus.CONFIRMED.value,
                    confidence=0.96,
                    metadata_json={"relationships": [{"target": e2, "type": "CONTROLS"}, {"target": e3, "type": "TRANSFERRED_TO"}]},
                ),
                CanonicalEntity(
                    case_id=case_obj.id,
                    entity_id=e2,
                    entity_type="ORGANIZATION",
                    canonical_name=f"Nexus Holdings {idx + 1:02d} (Synthetic)",
                    status=EntityStatus.CONFIRMED.value,
                    confidence=0.93,
                    metadata_json={"relationships": [{"target": e3, "type": "SENT_FUNDS_TO"}, {"target": e4, "type": "REGISTERED_AT"}]},
                ),
                CanonicalEntity(
                    case_id=case_obj.id,
                    entity_id=e3,
                    entity_type="ACCOUNT",
                    canonical_name=f"ACCT-{9000 + idx}-SIM",
                    status=EntityStatus.CONFIRMED.value,
                    confidence=0.91,
                    metadata_json={"relationships": [{"target": e5, "type": "SETTLED_WITH"}]},
                ),
                CanonicalEntity(
                    case_id=case_obj.id,
                    entity_id=e4,
                    entity_type="LOCATION",
                    canonical_name=f"Suite {100 + idx}, Cyber Hub (Sim)",
                    status=EntityStatus.CONFIRMED.value,
                    confidence=0.89,
                    metadata_json={"relationships": [{"target": e5, "type": "LINKED_TO"}]},
                ),
                CanonicalEntity(
                    case_id=case_obj.id,
                    entity_id=e5,
                    entity_type="ORGANIZATION",
                    canonical_name=f"Meridian Clearing {idx + 1:02d} (Synthetic)",
                    status=EntityStatus.RESOLVED.value,
                    confidence=0.84,
                    metadata_json={"relationships": []},
                ),
            ])

    session.commit()
    return seeded_count
