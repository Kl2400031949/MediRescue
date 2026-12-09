from datetime import date, timedelta
from uuid import uuid4

from conftest import TestingSessionLocal
from models import Facility, Medicine, Inventory


def setup_context(client, stock_quantity=100):
    suffix = uuid4().hex[:10]

    admin_email = f"admin_{suffix}@test.local"
    staff_email = f"staff_{suffix}@test.local"
    password = "TestPass123"

    admin_response = client.post("/api/auth/signup", json={
        "full_name": "Test Admin",
        "email": admin_email,
        "password": password,
        "role": "admin"
    })
    assert admin_response.status_code == 200

    staff_response = client.post("/api/auth/signup", json={
        "full_name": "Test Staff",
        "email": staff_email,
        "password": password,
        "role": "staff"
    })
    assert staff_response.status_code == 200

    admin_token = admin_response.json()["access_token"]
    staff_token = staff_response.json()["access_token"]

    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    staff_headers = {"Authorization": f"Bearer {staff_token}"}

    db = TestingSessionLocal()
    try:
        facility = Facility(
            name=f"Test Hospital {suffix}",
            location="Test Location",
            transport_days=2
        )
        medicine = Medicine(
            name=f"Test Medicine {suffix}",
            category="Test Category",
            unit="tablets"
        )

        db.add_all([facility, medicine])
        db.commit()
        db.refresh(facility)
        db.refresh(medicine)

        facility_id = facility.id
        medicine_id = medicine.id
    finally:
        db.close()

    inventory_response = client.post(
        "/api/admin/inventory",
        headers=admin_headers,
        json={
            "facility_id": facility_id,
            "medicine_id": medicine_id,
            "batch_number": f"BATCH-{suffix}",
            "quantity": stock_quantity,
            "daily_consumption": 5,
            "safety_stock": 10,
            "expiry_date": (date.today() + timedelta(days=180)).isoformat()
        }
    )
    assert inventory_response.status_code == 200
    inventory_id = inventory_response.json()["inventory"]["id"]

    assignment_response = client.post(
        "/api/staff/my-facility",
        headers=staff_headers,
        json={"facility_id": facility_id}
    )
    assert assignment_response.status_code == 200

    return {
        "admin_headers": admin_headers,
        "staff_headers": staff_headers,
        "facility_id": facility_id,
        "medicine_id": medicine_id,
        "inventory_id": inventory_id
    }


def submit_request(client, context, quantity=20):
    return client.post(
        "/api/staff/requests",
        headers=context["staff_headers"],
        json={
            "medicine_id": context["medicine_id"],
            "patient_reference": "TEST-PATIENT-001",
            "quantity": quantity,
            "urgency": "High",
            "notes": "Automated test request"
        }
    )


def test_staff_cannot_create_inventory(client):
    context = setup_context(client)

    response = client.post(
        "/api/admin/inventory",
        headers=context["staff_headers"],
        json={
            "facility_id": context["facility_id"],
            "medicine_id": context["medicine_id"],
            "batch_number": "UNAUTHORIZED",
            "quantity": 50,
            "expiry_date": (date.today() + timedelta(days=100)).isoformat()
        }
    )

    assert response.status_code == 403


def test_admin_can_view_inventory(client):
    context = setup_context(client)

    response = client.get(
        "/api/inventory",
        headers=context["admin_headers"]
    )

    assert response.status_code == 200
    assert any(
        item["id"] == context["inventory_id"]
        for item in response.json()
    )


def test_staff_can_view_inventory(client):
    context = setup_context(client)

    response = client.get(
        "/api/inventory",
        headers=context["staff_headers"]
    )

    assert response.status_code == 200
    assert any(
        item["id"] == context["inventory_id"]
        for item in response.json()
    )


def test_staff_cannot_access_admin_requests(client):
    context = setup_context(client)

    response = client.get(
        "/api/admin/requests",
        headers=context["staff_headers"]
    )

    assert response.status_code == 403


def test_admin_inventory_update(client):
    context = setup_context(client)

    response = client.put(
        f"/api/admin/inventory/{context['inventory_id']}",
        headers=context["admin_headers"],
        json={"quantity": 75}
    )

    assert response.status_code == 200
    assert response.json()["inventory"]["quantity"] == 75


def test_admin_inventory_delete(client):
    context = setup_context(client)

    response = client.delete(
        f"/api/admin/inventory/{context['inventory_id']}",
        headers=context["admin_headers"]
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Inventory batch deleted and audited"


def test_staff_can_submit_medicine_request(client):
    context = setup_context(client)

    response = submit_request(client, context)

    assert response.status_code == 200
    assert response.json()["request"]["status"] == "pending"
    assert response.json()["request"]["quantity"] == 20


def test_staff_cannot_request_without_facility(client):
    context = setup_context(client)

    client.delete(
        f"/api/admin/inventory/{context['inventory_id']}",
        headers=context["admin_headers"]
    )

    # Use a new staff account without a facility assignment.
    suffix = uuid4().hex[:10]
    signup = client.post("/api/auth/signup", json={
        "full_name": "Unassigned Staff",
        "email": f"unassigned_{suffix}@test.local",
        "password": "TestPass123",
        "role": "staff"
    })
    assert signup.status_code == 200

    headers = {
        "Authorization": f"Bearer {signup.json()['access_token']}"
    }

    response = client.post(
        "/api/staff/requests",
        headers=headers,
        json={
            "medicine_id": context["medicine_id"],
            "patient_reference": "TEST-PATIENT-002",
            "quantity": 5,
            "urgency": "Normal"
        }
    )

    assert response.status_code == 400


def test_invalid_request_urgency_rejected(client):
    context = setup_context(client)

    response = client.post(
        "/api/staff/requests",
        headers=context["staff_headers"],
        json={
            "medicine_id": context["medicine_id"],
            "patient_reference": "TEST-PATIENT-003",
            "quantity": 5,
            "urgency": "Emergency"
        }
    )

    assert response.status_code == 400


def test_complete_medicine_request_lifecycle(client):
    context = setup_context(client, stock_quantity=100)

    request_response = submit_request(client, context, quantity=25)
    assert request_response.status_code == 200

    request_id = request_response.json()["request"]["id"]

    approval = client.patch(
        f"/api/admin/requests/{request_id}/decision",
        headers=context["admin_headers"],
        json={
            "decision": "approve",
            "reason": "Approved for testing"
        }
    )
    assert approval.status_code == 200
    assert approval.json()["status"] == "approved"

    dispatch = client.post(
        f"/api/admin/requests/{request_id}/dispatch",
        headers=context["admin_headers"],
        json={"inventory_id": context["inventory_id"]}
    )
    assert dispatch.status_code == 200
    assert dispatch.json()["status"] == "dispatched"
    assert dispatch.json()["remaining_quantity"] == 75

    receipt = client.post(
        f"/api/staff/requests/{request_id}/receipt",
        headers=context["staff_headers"]
    )
    assert receipt.status_code == 200
    assert receipt.json()["status"] == "received"


def test_insufficient_stock_prevents_dispatch(client):
    context = setup_context(client, stock_quantity=10)

    request_response = submit_request(client, context, quantity=20)
    request_id = request_response.json()["request"]["id"]

    approval = client.patch(
        f"/api/admin/requests/{request_id}/decision",
        headers=context["admin_headers"],
        json={"decision": "approve"}
    )
    assert approval.status_code == 200

    dispatch = client.post(
        f"/api/admin/requests/{request_id}/dispatch",
        headers=context["admin_headers"],
        json={"inventory_id": context["inventory_id"]}
    )

    assert dispatch.status_code == 409
    assert dispatch.json()["detail"] == "Insufficient stock in the selected batch"

    db = TestingSessionLocal()
    try:
        stock = db.query(Inventory).filter(
            Inventory.id == context["inventory_id"]
        ).first()
        assert stock.quantity == 10
    finally:
        db.close()


def test_invalid_decision_rejected(client):
    context = setup_context(client)

    request_response = submit_request(client, context)
    request_id = request_response.json()["request"]["id"]

    response = client.patch(
        f"/api/admin/requests/{request_id}/decision",
        headers=context["admin_headers"],
        json={"decision": "cancel"}
    )

    assert response.status_code == 400


def test_receipt_before_dispatch_rejected(client):
    context = setup_context(client)

    request_response = submit_request(client, context)
    request_id = request_response.json()["request"]["id"]

    response = client.post(
        f"/api/staff/requests/{request_id}/receipt",
        headers=context["staff_headers"]
    )

    assert response.status_code == 409


def test_inventory_audit_endpoint(client):
    context = setup_context(client)

    response = client.get(
        "/api/admin/audit",
        headers=context["admin_headers"]
    )

    assert response.status_code == 200
    assert any(
        item["inventory_id"] == context["inventory_id"]
        and item["action"] == "CREATE"
        for item in response.json()
    )
