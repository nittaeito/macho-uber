from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from uuid import UUID
from datetime import date, time, datetime
from decimal import Decimal


# ===== Auth Schemas =====
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
    company_id: Optional[str] = None
    role: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ===== Company Schemas =====
class CompanyBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None
    subsidy_amount: int
    subsidy_reset_day: int = 1


class CompanyCreate(CompanyBase):
    pass


class CompanyResponse(CompanyBase):
    id: UUID
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Department Schemas =====
class DepartmentBase(BaseModel):
    name: str


class DepartmentCreate(DepartmentBase):
    company_id: UUID


class DepartmentResponse(DepartmentBase):
    id: UUID
    company_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Employee Schemas =====
class EmployeeBase(BaseModel):
    email: EmailStr
    full_name: str
    employee_number: Optional[str] = None
    role: str = "employee"


class EmployeeCreate(EmployeeBase):
    company_id: UUID
    department_id: Optional[UUID] = None
    password: str


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    employee_number: Optional[str] = None
    department_id: Optional[UUID] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class EmployeeResponse(EmployeeBase):
    id: UUID
    company_id: UUID
    department_id: Optional[UUID] = None
    is_active: bool
    created_at: datetime
    department: Optional[DepartmentResponse] = None

    class Config:
        from_attributes = True


class EmployeeWithSubsidy(EmployeeResponse):
    subsidy_remaining: int = 0
    subsidy_used: int = 0
    subsidy_total: int = 0


# ===== Vendor Schemas =====
class VendorBase(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    phone: Optional[str] = None
    business_hours: Optional[dict] = None
    min_order_amount: int = 0
    delivery_fee: int = 0


class VendorCreate(VendorBase):
    pass


class VendorResponse(VendorBase):
    id: UUID
    rating: Decimal
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ===== BentoMenu Schemas =====
class BentoMenuBase(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    price: int
    category: Optional[str] = None
    allergens: Optional[List[str]] = []
    calories: Optional[int] = None
    available_days: Optional[List[int]] = [1, 2, 3, 4, 5]


class BentoMenuCreate(BentoMenuBase):
    vendor_id: UUID


class BentoMenuUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    price: Optional[int] = None
    category: Optional[str] = None
    allergens: Optional[List[str]] = None
    calories: Optional[int] = None
    is_available: Optional[bool] = None
    available_days: Optional[List[int]] = None


class BentoMenuResponse(BentoMenuBase):
    id: UUID
    vendor_id: UUID
    is_available: bool
    created_at: datetime
    vendor: Optional[VendorResponse] = None

    class Config:
        from_attributes = True


class BentoMenuWithFavorite(BentoMenuResponse):
    is_favorite: bool = False


# ===== Order Schemas =====
class OrderItemBase(BaseModel):
    bento_menu_id: UUID
    quantity: int = 1


class OrderItemCreate(OrderItemBase):
    pass


class OrderItemResponse(OrderItemBase):
    id: UUID
    unit_price: int
    subtotal: int
    bento_menu: Optional[BentoMenuResponse] = None

    class Config:
        from_attributes = True


class OrderCreate(BaseModel):
    vendor_id: UUID
    delivery_date: date
    delivery_time: time
    delivery_address: str
    notes: Optional[str] = None
    items: List[OrderItemCreate]


class OrderUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class OrderResponse(BaseModel):
    id: UUID
    employee_id: UUID
    company_id: UUID
    vendor_id: UUID
    order_number: str
    delivery_date: date
    delivery_time: time
    delivery_address: str
    total_amount: int
    subsidy_used: int
    self_payment: int
    status: str
    notes: Optional[str] = None
    created_at: datetime
    items: List[OrderItemResponse] = []
    vendor: Optional[VendorResponse] = None

    class Config:
        from_attributes = True


# ===== SubsidyUsage Schemas =====
class SubsidyUsageResponse(BaseModel):
    id: UUID
    employee_id: UUID
    company_id: UUID
    year_month: str
    total_subsidy_amount: int
    used_amount: int
    remaining_amount: int
    created_at: datetime

    class Config:
        from_attributes = True


class SubsidyCalculation(BaseModel):
    total_amount: int
    subsidy_available: int
    subsidy_to_use: int
    self_payment: int
    remaining_after: int


# ===== Favorite Schemas =====
class FavoriteCreate(BaseModel):
    bento_menu_id: UUID


class FavoriteResponse(BaseModel):
    id: UUID
    employee_id: UUID
    bento_menu_id: UUID
    created_at: datetime
    bento_menu: Optional[BentoMenuResponse] = None

    class Config:
        from_attributes = True


# ===== Review Schemas =====
class ReviewCreate(BaseModel):
    order_id: UUID
    bento_menu_id: UUID
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class ReviewResponse(BaseModel):
    id: UUID
    order_id: UUID
    employee_id: UUID
    vendor_id: UUID
    bento_menu_id: UUID
    rating: int
    comment: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Dashboard / Analytics Schemas =====
class DashboardStats(BaseModel):
    total_orders_this_month: int
    total_subsidy_used: int
    total_self_payment: int
    popular_menus: List[dict]
    order_by_department: List[dict]


class EmployeeDashboard(BaseModel):
    subsidy_remaining: int
    subsidy_used: int
    subsidy_total: int
    recent_orders: List[OrderResponse]
    recommended_menus: List[BentoMenuResponse]

