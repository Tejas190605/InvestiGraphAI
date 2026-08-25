import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import RoleName
from tests.test_authentication import bearer
from tests.test_cases import create_test_user, login_user


@pytest.fixture
def setup_evidence_env(client: TestClient, db: Session):
    owner = create_test_user(db, "evd_owner", RoleName.ANALYST)
    owner_token = login_user(client, owner.username)

    other_user = create_test_user(db, "evd_other", RoleName.ANALYST)
    other_token = login_user(client, other_user.username)

    # Create Case
    case_resp = client.post(
        "/api/v1/cases",
        headers=bearer(owner_token),
        json={"name": "Evidence Test Case", "investigation_type": "FINANCIAL_CRIME"},
    )
    assert case_resp.status_code == 201
    case_data = case_resp.json()

    return {
        "owner": owner,
        "owner_token": owner_token,
        "other_user": other_user,
        "other_token": other_token,
        "case": case_data,
    }


def test_upload_valid_cdr_csv_success(client: TestClient, setup_evidence_env) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    token = env["owner_token"]

    csv_content = (
        "timestamp,caller,receiver,duration,cell_id\n"
        "2026-08-20T10:15:30Z,PHONE-001,PHONE-002,145,CELL-104\n"
        "2026-08-20T11:22:05Z,PHONE-002,PHONE-003,88,CELL-108\n"
    )

    response = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("cdr_test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "cdr_test.csv"
    assert data["evidence_id"].startswith("EVD-")
    assert data["source_type"] == "CDR"
    assert data["processing_status"] == "PROCESSED"
    assert data["validation_status"] == "SUCCESS"
    assert data["record_count"] == 2
    assert len(data["file_hash"]) == 64

    # Fetch canonical records
    evidence_id = data["evidence_id"]
    records_resp = client.get(
        f"/api/v1/evidence/{evidence_id}/records",
        headers=bearer(token),
    )
    assert records_resp.status_code == 200
    rec_data = records_resp.json()
    assert rec_data["total"] == 2
    rec1 = rec_data["items"][0]
    assert rec1["entity"] == "PHONE-001"
    assert rec1["relationship"] == "CONNECTED_TO"
    assert rec1["target"] == "PHONE-002"
    assert rec1["source_row"] == 2


def test_upload_valid_transactions_csv_success(client: TestClient, setup_evidence_env) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    token = env["owner_token"]

    csv_content = (
        "timestamp,source_wallet,destination_wallet,amount,currency,transaction_id\n"
        "2026-08-20T12:00:00Z,WALLET-001,WALLET-002,15000.00,USD,TXN-9001\n"
    )

    response = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("transactions.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["source_type"] == "TRANSACTION"
    assert data["record_count"] == 1

    records_resp = client.get(
        f"/api/v1/evidence/{data['evidence_id']}/records",
        headers=bearer(token),
    )
    rec = records_resp.json()["items"][0]
    assert rec["entity"] == "WALLET-001"
    assert rec["entity_type"] == "WALLET"
    assert rec["relationship"] == "TRANSFERRED_TO"
    assert rec["target"] == "WALLET-002"
    assert rec["target_type"] == "WALLET"


def test_upload_json_social_media_success(client: TestClient, setup_evidence_env) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    token = env["owner_token"]

    json_content = """
    {
      "records": [
        {
          "timestamp": "2026-08-20T14:00:00Z",
          "account_id": "SOC-USER-101",
          "platform": "FORUM",
          "interaction_type": "MESSAGE_SENT",
          "target_account": "SOC-USER-102"
        }
      ]
    }
    """

    response = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("social.json", io.BytesIO(json_content.encode("utf-8")), "application/json")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["record_count"] == 1
    assert data["source_type"] == "SOCIAL_MEDIA"


def test_duplicate_evidence_upload_rejected(client: TestClient, setup_evidence_env) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    token = env["owner_token"]

    csv_bytes = b"timestamp,caller,receiver\n2026-08-20T10:00:00Z,P1,P2\n"

    res1 = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("dup_test.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert res1.status_code == 201

    res2 = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("dup_test.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert res2.status_code == 409
    assert res2.json()["error"]["code"] == "DUPLICATE_EVIDENCE"


def test_unsupported_file_extension_rejected(client: TestClient, setup_evidence_env) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    token = env["owner_token"]

    response = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("malicious.exe", io.BytesIO(b"executable content"), "application/octet-stream")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"


def test_empty_file_rejected(client: TestClient, setup_evidence_env) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    token = env["owner_token"]

    response = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(token),
        files={"file": ("empty.csv", io.BytesIO(b""), "text/csv")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "EMPTY_FILE"


def test_idor_unauthorized_user_cannot_upload_list_get_or_archive_evidence(
    client: TestClient, setup_evidence_env
) -> None:
    env = setup_evidence_env
    case_id = env["case"]["case_id"]
    owner_token = env["owner_token"]
    other_token = env["other_token"]

    # Owner uploads initial evidence
    csv_bytes = b"timestamp,caller,receiver\n2026-08-20T10:00:00Z,P1,P2\n"
    evd_res = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(owner_token),
        files={"file": ("valid.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert evd_res.status_code == 201
    evd_id = evd_res.json()["evidence_id"]

    # Other unauthorized user attempts operations on Case A's evidence
    upload_fail = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        headers=bearer(other_token),
        files={"file": ("hack.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    list_fail = client.get(f"/api/v1/cases/{case_id}/evidence", headers=bearer(other_token))
    get_fail = client.get(f"/api/v1/evidence/{evd_id}", headers=bearer(other_token))
    archive_fail = client.delete(f"/api/v1/evidence/{evd_id}", headers=bearer(other_token))

    assert upload_fail.status_code == 403
    assert list_fail.status_code == 403
    assert get_fail.status_code == 403
    assert archive_fail.status_code == 403
