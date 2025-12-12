from sqlalchemy import (
    Column, String, Integer, Boolean, ForeignKey, 
    Text, Date, Time, DECIMAL, ARRAY, TIMESTAMP
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class Company(Base):
    __tablename__ = "companies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20))
    address = Column(Text)
    subsidy_amount = Column(Integer, nullable=False)
    subsidy_reset_day = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employees = relationship("Employee", back_populates="company")
    departments = relationship("Department", back_populates="company")
    orders = relationship("Order", back_populates="company")
    subsidy_usages = relationship("SubsidyUsage", back_populates="company")


class Department(Base):
    __tablename__ = "departments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"))
    name = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    company = relationship("Company", back_populates="departments")
    employees = relationship("Employee", back_populates="department")


class Employee(Base):
    __tablename__ = "employees"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"))
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    employee_number = Column(String(50))
    role = Column(String(20), default="employee")
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    company = relationship("Company", back_populates="employees")
    department = relationship("Department", back_populates="employees")
    orders = relationship("Order", back_populates="employee")
    favorites = relationship("Favorite", back_populates="employee")
    reviews = relationship("Review", back_populates="employee")
    subsidy_usages = relationship("SubsidyUsage", back_populates="employee")


class Vendor(Base):
    __tablename__ = "vendors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    image_url = Column(Text)
    phone = Column(String(20))
    business_hours = Column(JSONB)
    min_order_amount = Column(Integer, default=0)
    delivery_fee = Column(Integer, default=0)
    rating = Column(DECIMAL(2, 1), default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    menus = relationship("BentoMenu", back_populates="vendor")
    orders = relationship("Order", back_populates="vendor")
    reviews = relationship("Review", back_populates="vendor")


class BentoMenu(Base):
    __tablename__ = "bento_menus"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"))
    name = Column(String(255), nullable=False)
    description = Column(Text)
    image_url = Column(Text)
    price = Column(Integer, nullable=False)
    category = Column(String(50))
    allergens = Column(ARRAY(Text))
    calories = Column(Integer)
    is_available = Column(Boolean, default=True)
    available_days = Column(ARRAY(Integer))
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    vendor = relationship("Vendor", back_populates="menus")
    order_items = relationship("OrderItem", back_populates="bento_menu")
    favorites = relationship("Favorite", back_populates="bento_menu")
    reviews = relationship("Review", back_populates="bento_menu")


class Order(Base):
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"))
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"))
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="SET NULL"))
    order_number = Column(String(50), unique=True, nullable=False)
    delivery_date = Column(Date, nullable=False)
    delivery_time = Column(Time, nullable=False)
    delivery_address = Column(Text, nullable=False)
    total_amount = Column(Integer, nullable=False)
    subsidy_used = Column(Integer, default=0)
    self_payment = Column(Integer, default=0)
    status = Column(String(20), default="pending")
    notes = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employee = relationship("Employee", back_populates="orders")
    company = relationship("Company", back_populates="orders")
    vendor = relationship("Vendor", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    review = relationship("Review", back_populates="order", uselist=False)


class OrderItem(Base):
    __tablename__ = "order_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"))
    bento_menu_id = Column(UUID(as_uuid=True), ForeignKey("bento_menus.id", ondelete="SET NULL"))
    quantity = Column(Integer, nullable=False, default=1)
    unit_price = Column(Integer, nullable=False)
    subtotal = Column(Integer, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    order = relationship("Order", back_populates="items")
    bento_menu = relationship("BentoMenu", back_populates="order_items")


class SubsidyUsage(Base):
    __tablename__ = "subsidy_usages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"))
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"))
    year_month = Column(String(7), nullable=False)
    total_subsidy_amount = Column(Integer, nullable=False)
    used_amount = Column(Integer, default=0)
    remaining_amount = Column(Integer, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employee = relationship("Employee", back_populates="subsidy_usages")
    company = relationship("Company", back_populates="subsidy_usages")


class Favorite(Base):
    __tablename__ = "favorites"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"))
    bento_menu_id = Column(UUID(as_uuid=True), ForeignKey("bento_menus.id", ondelete="CASCADE"))
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    employee = relationship("Employee", back_populates="favorites")
    bento_menu = relationship("BentoMenu", back_populates="favorites")


class Review(Base):
    __tablename__ = "reviews"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"))
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"))
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"))
    bento_menu_id = Column(UUID(as_uuid=True), ForeignKey("bento_menus.id", ondelete="CASCADE"))
    rating = Column(Integer, nullable=False)
    comment = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    order = relationship("Order", back_populates="review")
    employee = relationship("Employee", back_populates="reviews")
    vendor = relationship("Vendor", back_populates="reviews")
    bento_menu = relationship("BentoMenu", back_populates="reviews")

