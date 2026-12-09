from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, UniqueConstraint
from database import Base

class UserFacility(Base):
    __tablename__ = "user_facilities"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    facility_id = Column(Integer, ForeignKey("facilities.id"), nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow)

class MedicineRequest(Base):
    __tablename__ = "medicine_requests"
    id = Column(Integer, primary_key=True, index=True)
    requested_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    facility_id = Column(Integer, ForeignKey("facilities.id"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("medicines.id"), nullable=False)
    patient_reference = Column(String(150), nullable=False)
    quantity = Column(Integer, nullable=False)
    urgency = Column(String(30), default="Normal")
    notes = Column(Text)
    status = Column(String(30), default="pending", nullable=False)
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    decision_reason = Column(Text)
    source_inventory_id = Column(Integer, ForeignKey("inventory.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class InventoryAudit(Base):
    __tablename__ = "inventory_audit"
    id = Column(Integer, primary_key=True, index=True)
    inventory_id = Column(Integer)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(50), nullable=False)
    before_data = Column(Text)
    after_data = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
