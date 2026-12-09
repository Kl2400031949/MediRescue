import json
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import update
from sqlalchemy.orm import Session

from database import Base, engine, get_db
import models
from models import Facility, Medicine, Inventory
from auth_models import User
from auth import get_current_user, require_admin, require_staff
from operations_models import UserFacility, MedicineRequest, InventoryAudit

Base.metadata.create_all(bind=engine)

router = APIRouter(prefix="/api", tags=["Operations"])


def audit(db, actor_id, inventory_id, action, before=None, after=None):
    db.add(InventoryAudit(
        actor_id=actor_id,
        inventory_id=inventory_id,
        action=action,
        before_data=json.dumps(before, default=str) if before is not None else None,
        after_data=json.dumps(after, default=str) if after is not None else None
    ))


def inventory_data(row):
    return {
        "id": row.id,
        "facility_id": row.facility_id,
        "medicine_id": row.medicine_id,
        "batch_number": row.batch_number,
        "quantity": row.quantity,
        "daily_consumption": row.daily_consumption,
        "safety_stock": row.safety_stock,
        "expiry_date": row.expiry_date
    }


def request_data(db, req):
    medicine = db.query(Medicine).filter(Medicine.id == req.medicine_id).first()
    facility = db.query(Facility).filter(Facility.id == req.facility_id).first()
    staff = db.query(User).filter(User.id == req.requested_by).first()
    return {
        "id": req.id,
        "patient_reference": req.patient_reference,
        "medicine_id": req.medicine_id,
        "medicine_name": medicine.name if medicine else "Unknown",
        "facility_id": req.facility_id,
        "facility_name": facility.name if facility else "Unknown",
        "staff_name": staff.full_name if staff else "Unknown",
        "quantity": req.quantity,
        "urgency": req.urgency,
        "notes": req.notes,
        "status": req.status,
        "decision_reason": req.decision_reason,
        "source_inventory_id": req.source_inventory_id,
        "created_at": req.created_at,
        "updated_at": req.updated_at
    }


class FacilityInput(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    location: str = Field(min_length=2, max_length=300)
    transport_days: float = Field(default=1, ge=0)


class InventoryInput(BaseModel):
    facility_id: int
    medicine_id: int
    batch_number: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=0)
    daily_consumption: float = Field(default=1, ge=0)
    safety_stock: int = Field(default=5, ge=0)
    expiry_date: date


class InventoryUpdate(BaseModel):
    facility_id: int | None = None
    medicine_id: int | None = None
    batch_number: str | None = None
    quantity: int | None = Field(default=None, ge=0)
    daily_consumption: float | None = Field(default=None, ge=0)
    safety_stock: int | None = Field(default=None, ge=0)
    expiry_date: date | None = None


class FacilityAssignment(BaseModel):
    facility_id: int


class RequestInput(BaseModel):
    medicine_id: int
    patient_reference: str = Field(min_length=1, max_length=150)
    quantity: int = Field(gt=0, le=100000)
    urgency: str = "Normal"
    notes: str | None = None


class DecisionInput(BaseModel):
    decision: str
    reason: str | None = None


class DispatchInput(BaseModel):
    inventory_id: int


# ---------- SHARED READ-ONLY DATA ----------

@router.get("/facilities")
def list_facilities(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return [
        {"id": f.id, "name": f.name, "location": f.location,
         "transport_days": f.transport_days}
        for f in db.query(Facility).order_by(Facility.name).all()
    ]


@router.get("/medicines")
def list_medicines(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return [
        {"id": m.id, "name": m.name, "category": m.category, "unit": m.unit}
        for m in db.query(Medicine).order_by(Medicine.name).all()
    ]


@router.get("/inventory")
def list_inventory(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    rows = (
        db.query(Inventory, Medicine, Facility)
        .join(Medicine, Inventory.medicine_id == Medicine.id)
        .join(Facility, Inventory.facility_id == Facility.id)
        .order_by(Facility.name, Medicine.name, Inventory.expiry_date)
        .all()
    )
    return [
        {
            **inventory_data(stock),
            "medicine_name": medicine.name,
            "medicine_category": medicine.category,
            "unit": medicine.unit,
            "facility_name": facility.name,
            "facility_location": facility.location,
            "days_of_cover": (
                round(stock.quantity / stock.daily_consumption, 1)
                if stock.daily_consumption else None
            )
        }
        for stock, medicine, facility in rows
    ]


# ---------- STAFF FACILITY ASSIGNMENT ----------

@router.get("/staff/my-facility")
def my_facility(
    db: Session = Depends(get_db),
    user=Depends(require_staff)
):
    assignment = db.query(UserFacility).filter(
        UserFacility.user_id == user.id
    ).first()

    if not assignment:
        return {"assigned": False, "facility": None}

    facility = db.query(Facility).filter(
        Facility.id == assignment.facility_id
    ).first()

    return {
        "assigned": bool(facility),
        "facility": (
            {"id": facility.id, "name": facility.name, "location": facility.location}
            if facility else None
        )
    }


@router.post("/staff/my-facility")
def select_my_facility(
    data: FacilityAssignment,
    db: Session = Depends(get_db),
    user=Depends(require_staff)
):
    facility = db.query(Facility).filter(
        Facility.id == data.facility_id
    ).first()
    if not facility:
        raise HTTPException(404, "Facility not found")

    assignment = db.query(UserFacility).filter(
        UserFacility.user_id == user.id
    ).first()

    if assignment:
        assignment.facility_id = facility.id
    else:
        db.add(UserFacility(user_id=user.id, facility_id=facility.id))

    db.commit()
    return {"message": "Facility selected", "facility_id": facility.id}


# ---------- ADMIN: STAFF ASSIGNMENT ----------

@router.get("/admin/staff")
def list_staff(
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    staff = db.query(User).filter(User.role == "staff").order_by(User.full_name).all()
    result = []
    for person in staff:
        assignment = db.query(UserFacility).filter(
            UserFacility.user_id == person.id
        ).first()
        facility = db.query(Facility).filter(
            Facility.id == assignment.facility_id
        ).first() if assignment else None
        result.append({
            "id": person.id,
            "full_name": person.full_name,
            "email": person.email,
            "facility_id": facility.id if facility else None,
            "facility_name": facility.name if facility else None
        })
    return result


@router.put("/admin/staff/{user_id}/facility")
def assign_staff(
    user_id: int,
    data: FacilityAssignment,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    person = db.query(User).filter(
        User.id == user_id, User.role == "staff"
    ).first()
    facility = db.query(Facility).filter(
        Facility.id == data.facility_id
    ).first()
    if not person or not facility:
        raise HTTPException(404, "Staff member or facility not found")

    assignment = db.query(UserFacility).filter(
        UserFacility.user_id == user_id
    ).first()
    if assignment:
        assignment.facility_id = facility.id
    else:
        db.add(UserFacility(user_id=user_id, facility_id=facility.id))

    db.commit()
    return {"message": "Staff facility assignment updated"}


# ---------- ADMIN: FACILITY MANAGEMENT ----------

@router.post("/admin/facilities")
def create_facility(
    data: FacilityInput,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    facility = Facility(**data.model_dump())
    db.add(facility)
    db.commit()
    db.refresh(facility)
    return {"message": "Facility created", "id": facility.id}


@router.put("/admin/facilities/{facility_id}")
def update_facility(
    facility_id: int,
    data: FacilityInput,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility:
        raise HTTPException(404, "Facility not found")
    for key, value in data.model_dump().items():
        setattr(facility, key, value)
    db.commit()
    return {"message": "Facility updated"}


# ---------- ADMIN: INVENTORY MANAGEMENT ----------

@router.post("/admin/inventory")
def create_inventory(
    data: InventoryInput,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    if not db.query(Facility).filter(Facility.id == data.facility_id).first():
        raise HTTPException(404, "Facility not found")
    if not db.query(Medicine).filter(Medicine.id == data.medicine_id).first():
        raise HTTPException(404, "Medicine not found")

    stock = Inventory(**data.model_dump())
    db.add(stock)
    db.flush()
    audit(db, admin.id, stock.id, "CREATE", after=inventory_data(stock))
    db.commit()
    db.refresh(stock)
    return {"message": "Inventory batch created", "inventory": inventory_data(stock)}


@router.put("/admin/inventory/{inventory_id}")
def update_inventory(
    inventory_id: int,
    data: InventoryUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    stock = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not stock:
        raise HTTPException(404, "Inventory batch not found")

    before = inventory_data(stock)
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(stock, key, value)
    after = inventory_data(stock)
    audit(db, admin.id, stock.id, "UPDATE", before, after)
    db.commit()
    return {"message": "Inventory updated", "inventory": after}


@router.delete("/admin/inventory/{inventory_id}")
def delete_inventory(
    inventory_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    stock = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not stock:
        raise HTTPException(404, "Inventory batch not found")

    if db.query(MedicineRequest).filter(
        MedicineRequest.source_inventory_id == inventory_id
    ).first():
        raise HTTPException(409, "This batch is referenced by a medicine request")

    before = inventory_data(stock)
    audit(db, admin.id, stock.id, "DELETE", before=before)
    db.delete(stock)
    db.commit()
    return {"message": "Inventory batch deleted and audited"}


# ---------- STAFF: MEDICINE REQUESTS ----------

@router.post("/staff/requests")
def create_request(
    data: RequestInput,
    db: Session = Depends(get_db),
    user=Depends(require_staff)
):
    assignment = db.query(UserFacility).filter(
        UserFacility.user_id == user.id
    ).first()
    if not assignment:
        raise HTTPException(400, "Select your hospital facility before requesting medicine")

    if not db.query(Medicine).filter(Medicine.id == data.medicine_id).first():
        raise HTTPException(404, "Medicine not found")

    if data.urgency.lower() not in ["normal", "high", "critical"]:
        raise HTTPException(400, "Urgency must be Normal, High or Critical")

    req = MedicineRequest(
        requested_by=user.id,
        facility_id=assignment.facility_id,
        medicine_id=data.medicine_id,
        patient_reference=data.patient_reference.strip(),
        quantity=data.quantity,
        urgency=data.urgency.title(),
        notes=data.notes
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"message": "Medicine request submitted", "request": request_data(db, req)}


@router.get("/staff/requests")
def my_requests(
    db: Session = Depends(get_db),
    user=Depends(require_staff)
):
    rows = db.query(MedicineRequest).filter(
        MedicineRequest.requested_by == user.id
    ).order_by(MedicineRequest.created_at.desc()).all()
    return [request_data(db, req) for req in rows]


@router.post("/staff/requests/{request_id}/receipt")
def confirm_receipt(
    request_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_staff)
):
    req = db.query(MedicineRequest).filter(
        MedicineRequest.id == request_id,
        MedicineRequest.requested_by == user.id
    ).first()
    if not req:
        raise HTTPException(404, "Request not found")

    if req.status != "dispatched":
        raise HTTPException(409, "Only dispatched requests can be received")

    req.status = "received"
    req.updated_at = datetime.utcnow()
    db.commit()
    return {"message": "Receipt confirmed", "status": req.status}


# ---------- ADMIN: REQUEST REVIEW AND DISPATCH ----------

@router.get("/admin/requests")
def all_requests(
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    rows = db.query(MedicineRequest).order_by(
        MedicineRequest.created_at.desc()
    ).all()
    return [request_data(db, req) for req in rows]


@router.patch("/admin/requests/{request_id}/decision")
def decide_request(
    request_id: int,
    data: DecisionInput,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    decision = data.decision.lower().strip()
    if decision not in ["approve", "reject"]:
        raise HTTPException(400, "Decision must be approve or reject")

    req = db.query(MedicineRequest).filter(
        MedicineRequest.id == request_id
    ).first()
    if not req:
        raise HTTPException(404, "Request not found")
    if req.status != "pending":
        raise HTTPException(409, "This request has already been reviewed")

    req.status = "approved" if decision == "approve" else "rejected"
    req.reviewed_by = admin.id
    req.decision_reason = data.reason
    req.updated_at = datetime.utcnow()
    db.commit()
    return {"message": "Request reviewed", "status": req.status}


@router.post("/admin/requests/{request_id}/dispatch")
def dispatch_request(
    request_id: int,
    data: DispatchInput,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    req = db.query(MedicineRequest).filter(
        MedicineRequest.id == request_id
    ).first()
    if not req:
        raise HTTPException(404, "Request not found")
    if req.status != "approved":
        raise HTTPException(409, "Only approved requests can be dispatched")

    stock = db.query(Inventory).filter(
        Inventory.id == data.inventory_id,
        Inventory.medicine_id == req.medicine_id
    ).first()
    if not stock:
        raise HTTPException(404, "Matching inventory batch not found")

    before = inventory_data(stock)

    # Atomic conditional deduction prevents dispatching more than available stock.
    result = db.execute(
        update(Inventory)
        .where(
            Inventory.id == stock.id,
            Inventory.quantity >= req.quantity
        )
        .values(quantity=Inventory.quantity - req.quantity)
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Insufficient stock in the selected batch")

    db.refresh(stock)
    after = inventory_data(stock)
    audit(db, admin.id, stock.id, "REQUEST_DISPATCH", before, after)

    req.source_inventory_id = stock.id
    req.status = "dispatched"
    req.updated_at = datetime.utcnow()
    db.commit()

    return {
        "message": "Request dispatched and inventory deducted",
        "status": req.status,
        "source_facility_id": stock.facility_id,
        "remaining_quantity": stock.quantity
    }


@router.get("/admin/audit")
def inventory_audit(
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    rows = db.query(InventoryAudit).order_by(
        InventoryAudit.created_at.desc()
    ).limit(200).all()
    return [
        {
            "id": row.id,
            "inventory_id": row.inventory_id,
            "actor_id": row.actor_id,
            "action": row.action,
            "before": row.before_data,
            "after": row.after_data,
            "created_at": row.created_at
        }
        for row in rows
    ]
