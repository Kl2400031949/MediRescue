
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date
from database import Base


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    location = Column(String)
    transport_days = Column(Float, default=1)


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String)
    unit = Column(String, default="units")


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id"))
    medicine_id = Column(Integer, ForeignKey("medicines.id"))
    batch_number = Column(String)
    quantity = Column(Integer, default=0)
    daily_consumption = Column(Float, default=1)
    safety_stock = Column(Integer, default=5)
    expiry_date = Column(Date)


class Consumption(Base):
    __tablename__ = "consumption"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id"))
    medicine_id = Column(Integer, ForeignKey("medicines.id"))
    date = Column(Date)
    quantity_used = Column(Integer)
