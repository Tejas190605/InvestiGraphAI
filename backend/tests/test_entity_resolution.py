import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import RoleName
from app.services.entity_normalization import (
    normalize_device,
    normalize_email,
    normalize_ip,
    normalize_name,
    normalize_phone,
    normalize_wallet,
)
from tests.test_authentication import bearer
from tests.test_cases import create_test_user, login_user


def test_identifier_normalization_rules():
    # Phone Normalization
    p1, conf1 = normalize_phone("+91 98765 43210")
    assert p1 == "+919876543210" and conf1 is True

    p2, conf2 = normalize_phone("09876543210")
    assert p2 == "+919876543210" and conf2 is True

    p3, conf3 = normalize_phone("9876543210")
    assert p3 == "+919876543210" and conf3 is True

    # Email Normalization (preserving plus tags and dots)
    e1 = normalize_email(" User.Name+tag@Example.COM ")
    assert e1 == "user.name+tag@example.com"

    # IP Normalization (IPv4 & IPv6 via ipaddress)
    ip1 = normalize_ip(" 192.168.1.1 ")
    assert ip1 == "192.168.1.1"

    ip6 = normalize_ip(" 2001:0db8:85a3:0000:0000:8a2e:0370:7334 ")
    assert ip6 == "2001:db8:85a3::8a2e:370:7334"

    # Wallet Normalization (Hex ETH lowercased, BTC base58 case-preserved)
    w_eth = normalize_wallet(" 0xABC123DEF456 ")
    assert w_eth == "0xabc123def456"

    w_btc = normalize_wallet(" 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa ")
    assert w_btc == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"

    # Device Normalization
    d1 = normalize_device(" dev-99-aa ")
    assert d1 == "DEV-99-AA"

    # Name Normalization
    n1 = normalize_name("  Rahul   Sharma  ")
    assert n1 == "rahul sharma"


@pytest.fixture
def setup_entity_env(client: TestClient, db: Session):
    owner = create_test_user(db, "entity_analyst", RoleName.ANALYST)
    owner_token = login_user(client, owner.username)

    other_analyst = create_test_user(db, "entity_other", RoleName.ANALYST)
    other_token = login_user(client, other_analyst.username)

    viewer = create_test_user(db, "entity_viewer", RoleName.VIEWER)
    viewer_token = login_user(client, viewer.username)

    # Case A
    case_resp_a = client.post(
        "/api/v1/cases",
        headers=bearer(owner_token),
        json={"name": "Operation Titan", "investigation_type": "CYBER_FRAUD"},
    )
    assert case_resp_a.status_code == 201
    case_a = case_resp_a.json()

    # Case B (for IDOR check)
    case_resp_b = client.post(
        "/api/v1/cases",
        headers=bearer(other_token),
        json={"name": "Operation Isolated", "investigation_type": "MONEY_LAUNDERING"},
    )
    assert case_resp_b.status_code == 201
    case_b = case_resp_b.json()

    return {
        "owner": owner,
        "owner_token": owner_token,
        "other_analyst": other_analyst,
        "other_token": other_token,
        "viewer": viewer,
        "viewer_token": viewer_token,
        "case_a": case_a,
        "case_b": case_b,
    }


def test_entity_resolution_pipeline(client: TestClient, setup_entity_env) -> None:
    env = setup_entity_env
    case_id = env["case_a"]["case_id"]
    token = env["owner_token"]

    # 1. Upload CDR Evidence
    cdr_csv = (
        "timestamp,caller,receiver,duration,cell_id\n"
        "2026-08-20T10:15:30Z,+919876543210,+919876543211,145,CELL-104\n"
        "2026-08-20T11:22:05Z,+919876543211,+919876543212,88,CELL-108\n"
    )
    client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("cdr_file.csv", io.BytesIO(cdr_csv.encode("utf-8")), "text/csv")},
    )

    # 2. Upload Transaction Evidence (Cross-evidence phone & wallet match)
    tx_csv = (
        "timestamp,source_wallet,destination_wallet,amount,currency\n"
        "2026-08-20T12:00:00Z,0x1111222233334444555566667777888899990000,0xAAAABBBBCCCCDDDDEEEEFFFF00001111,5000,USD\n"
    )
    client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("tx_file.csv", io.BytesIO(tx_csv.encode("utf-8")), "text/csv")},
    )

    # 3. Run Entity Resolution
    run_resp = client.post(
        f"/api/v1/cases/{case_id}/entity-resolution/run",
        headers=bearer(token),
    )
    assert run_resp.status_code == 200
    run_data = run_resp.json()
    assert run_data["entities_created"] > 0

    # 4. List Entities
    list_resp = client.get(
        f"/api/v1/cases/{case_id}/entities",
        headers=bearer(token),
    )
    assert list_resp.status_code == 200
    entities = list_resp.json()["items"]
    assert len(entities) >= 4

    # Verify Provenance on first entity
    first_ent = entities[0]
    assert first_ent["evidence_count"] >= 1
    assert len(first_ent["identifiers"]) >= 1
    assert "source_evidence_id" in first_ent["identifiers"][0]
    assert "source_record_id" in first_ent["identifiers"][0]

    # 5. List Resolution Stats
    stats_resp = client.get(
        f"/api/v1/cases/{case_id}/entities/stats",
        headers=bearer(token),
    )
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["total_entities"] == len(entities)


def test_conservative_overmerge_prevention(client: TestClient, setup_entity_env) -> None:
    """Ensure two PERSON entities sharing an IP address are NOT automatically merged."""
    env = setup_entity_env
    case_id = env["case_a"]["case_id"]
    token = env["owner_token"]

    ip_log_csv = (
        "timestamp,user_id,ip_address,status\n"
        "2026-08-20T10:00:00Z,Rahul Sharma,192.168.1.100,SUCCESS\n"
        "2026-08-20T10:05:00Z,Vikram Singh,192.168.1.100,SUCCESS\n"
    )
    client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("ip_log.csv", io.BytesIO(ip_log_csv.encode("utf-8")), "text/csv")},
    )

    client.post(
        f"/api/v1/cases/{case_id}/entity-resolution/run",
        headers=bearer(token),
    )

    # Check candidates for Rahul Sharma vs Vikram Singh
    candidates_resp = client.get(
        f"/api/v1/cases/{case_id}/entity-candidates",
        headers=bearer(token),
    )
    assert candidates_resp.status_code == 200
    cands = candidates_resp.json()["items"]

    # Verify that Rahul Sharma and Vikram Singh were NOT auto-merged
    for c in cands:
        name1 = c["source_entity"]["canonical_name"]
        name2 = c["target_entity"]["canonical_name"]
        if ("Rahul" in name1 and "Vikram" in name2) or ("Vikram" in name1 and "Rahul" in name2):
            # If a candidate exists, it must NOT be CONFIRMED automatically
            assert c["status"] != "CONFIRMED"


def test_candidate_review_and_authorization(client: TestClient, setup_entity_env) -> None:
    env = setup_entity_env
    case_a_id = env["case_a"]["case_id"]
    case_b_id = env["case_b"]["case_id"]
    token_a = env["owner_token"]
    token_b = env["other_token"]
    viewer_token = env["viewer_token"]

    # Upload evidence to Case A
    cdr_csv = (
        "timestamp,caller,receiver,duration,cell_id\n"
        "2026-08-20T10:15:30Z,Rahul Sharma,Rahul S,145,CELL-104\n"
    )
    client.post(
        f"/api/v1/cases/{case_a_id}/evidence",
        headers=bearer(token_a),
        files={"file": ("fuzzy_name.csv", io.BytesIO(cdr_csv.encode("utf-8")), "text/csv")},
    )

    client.post(
        f"/api/v1/cases/{case_a_id}/entity-resolution/run",
        headers=bearer(token_a),
    )

    # IDOR check: User B trying to access Case A entities -> DENIED (403)
    idor_resp = client.get(
        f"/api/v1/cases/{case_a_id}/entities",
        headers=bearer(token_b),
    )
    assert idor_resp.status_code == 403

    # Candidate Review by Viewer -> DENIED (403 - viewer read only)
    cands_resp = client.get(
        f"/api/v1/cases/{case_a_id}/entity-candidates",
        headers=bearer(token_a),
    )
    assert cands_resp.status_code == 200
    cands = cands_resp.json()["items"]

    if cands:
        cand_id = cands[0]["id"]
        viewer_review_resp = client.patch(
            f"/api/v1/entity-candidates/{cand_id}",
            headers=bearer(viewer_token),
            json={"status": "CONFIRMED"},
        )
        assert viewer_review_resp.status_code == 403

        # Authorized Analyst Candidate Review -> SUCCESS (200)
        analyst_review_resp = client.patch(
            f"/api/v1/entity-candidates/{cand_id}",
            headers=bearer(token_a),
            json={"status": "CONFIRMED"},
        )
        assert analyst_review_resp.status_code == 200
        assert analyst_review_resp.json()["status"] == "CONFIRMED"
