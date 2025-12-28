from pydantic import BaseModel, Field
from typing import Union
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
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str
    company_code: str
    full_name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    employee_number: Optional[str] = None


# ===== Company Schemas =====
class CompanyBase(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    prefecture: Optional[str] = None
    city: Optional[str] = None
    building: Optional[str] = None
    subsidy_amount: int
    subsidy_reset_day: int = 1


class CompanyCreate(CompanyBase):
    pass


class CompanyResponse(CompanyBase):
    id: UUID
    company_code: str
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
    email: str
    full_name: str
    employee_number: Optional[str] = None
    role: str = "employee"
    user_type: str = "employee"  # employee, company_admin, restaurant_owner, macho_staff


class EmployeeCreate(EmployeeBase):
    company_id: UUID
    department_id: Optional[UUID] = None
    password: str


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    employee_number: Optional[str] = None
    department_id: Optional[UUID] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None


class EmployeeResponse(EmployeeBase):
    id: UUID
    company_id: Optional[UUID] = None  # MACHOスタッフはNULL可
    department_id: Optional[UUID] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    email_verified: bool = False
    macho_level: int = 1
    total_orders: int = 0
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    is_active: bool
    created_at: datetime
    department: Optional[DepartmentResponse] = None

    class Config:
        from_attributes = True


class EmployeeWithSubsidy(EmployeeResponse):
    subsidy_remaining: int = 0
    subsidy_used: int = 0
    subsidy_total: int = 0
    user_type: str = "employee"  # 明示的に追加


class EmployeeProfileResponse(EmployeeResponse):
    macho_level_name: str
    budget_info: dict


# ===== Vendor Schemas =====
class VendorBase(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    business_hours: Optional[dict] = None
    preparation_time: int = 30
    min_order_amount: int = 0
    delivery_fee: int = 0


class VendorCreate(VendorBase):
    pass


class VendorResponse(VendorBase):
    id: UUID
    rating: Decimal
    is_approved: bool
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
    delivery_time_slot: Optional[str] = None
    delivery_address: str
    notes: Optional[str] = None
    items: List[OrderItemCreate]


class WeeklyOrderCreate(BaseModel):
    """翌週（月〜金）5日分の注文を作成"""
    vendor_id: UUID
    delivery_time: time
    delivery_time_slot: Optional[str] = None
    delivery_address: str
    notes: Optional[str] = None
    items: List[OrderItemCreate]  # 各日の注文内容（同じ内容を5日分）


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
    delivery_time_slot: Optional[str] = None
    delivery_address: str
    subtotal: int
    delivery_fee: int
    total_amount: int
    subsidy_used: int
    self_payment: int
    company_subsidy: int = 0
    user_payment: int = 0
    status: str
    notes: Optional[str] = None
    ordered_at: Optional[datetime] = None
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


# ===== MonthlyUsage Schemas =====
class MonthlyUsageResponse(BaseModel):
    id: UUID
    employee_id: UUID
    company_id: UUID
    year_month: str
    total_amount: int
    order_count: int
    subscription_fee: int
    remaining_budget: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BudgetInfoResponse(BaseModel):
    total_budget: int
    used_amount: int
    remaining_budget: int
    order_count: int
    remaining_meals: int
    year_month: str


class MachoLevelInfoResponse(BaseModel):
    level: int
    level_name: str
    total_orders: int
    next_level_threshold: Optional[int] = None


# ===== Community Schemas =====
class PostCreate(BaseModel):
    content: str
    image_url: Optional[str] = None


class PostUpdate(BaseModel):
    content: Optional[str] = None
    image_url: Optional[str] = None


class PostResponse(BaseModel):
    id: UUID
    employee_id: UUID
    content: str
    image_url: Optional[str] = None
    likes_count: int
    comments_count: int
    created_at: datetime
    updated_at: datetime
    employee: Optional[EmployeeResponse] = None

    class Config:
        from_attributes = True


class PostLikeResponse(BaseModel):
    id: UUID
    post_id: UUID
    employee_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class CommentCreate(BaseModel):
    content: str


class CommentUpdate(BaseModel):
    content: str


class CommentResponse(BaseModel):
    id: UUID
    post_id: UUID
    employee_id: UUID
    content: str
    created_at: datetime
    updated_at: datetime
    employee: Optional[EmployeeResponse] = None

    class Config:
        from_attributes = True


class FollowResponse(BaseModel):
    id: UUID
    follower_id: UUID
    following_id: UUID
    created_at: datetime
    follower: Optional[EmployeeResponse] = None
    following: Optional[EmployeeResponse] = None

    class Config:
        from_attributes = True


# ===== 配達員用スキーマ =====

class DeliveryOrderResponse(BaseModel):
    id: UUID
    order_id: UUID
    staff_id: Optional[UUID] = None
    status: str
    accepted_at: Optional[datetime] = None
    picked_up_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    pickup_location: Optional[dict] = None
    delivery_location: Optional[dict] = None
    delivery_fee: Optional[Decimal] = None
    delivery_distance: Optional[Decimal] = None
    estimated_time: Optional[int] = None
    delivery_method: str = "hand_to_hand"
    pickup_photo_url: Optional[str] = None
    delivery_photo_url: Optional[str] = None
    delivery_notes: Optional[str] = None
    rating: Optional[int] = None
    review_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    order: Optional[OrderResponse] = None
    
    class Config:
        from_attributes = True


class DeliveryRequestResponse(BaseModel):
    """配達リクエスト（配達員未割当の注文）"""
    order_id: UUID
    order_number: str
    vendor_name: str
    vendor_address: Optional[str] = None
    delivery_address: str
    delivery_date: date
    delivery_time_slot: Optional[str] = None
    total_amount: int
    delivery_fee: Optional[Decimal] = None
    items: List[dict] = []
    estimated_distance: Optional[Decimal] = None
    estimated_time: Optional[int] = None


class DeliveryDashboardResponse(BaseModel):
    """配達員ダッシュボード"""
    is_online: bool
    today_completed: int
    today_earnings: Decimal
    average_rating: Optional[Decimal] = None
    active_deliveries: List[DeliveryOrderResponse] = []
    new_requests: List[DeliveryRequestResponse] = []


class DeliveryStatusUpdate(BaseModel):
    status: str


class DeliveryLocationUpdate(BaseModel):
    latitude: Decimal
    longitude: Decimal
    accuracy: Optional[Decimal] = None


class DeliveryPickupComplete(BaseModel):
    photo_url: Optional[str] = None
    notes: Optional[str] = None


class DeliveryComplete(BaseModel):
    delivery_method: str = "hand_to_hand"  # hand_to_hand, contactless
    photo_url: Optional[str] = None
    notes: Optional[str] = None


class DeliveryHistoryResponse(BaseModel):
    id: UUID
    order_id: UUID
    order_number: str
    vendor_name: str
    delivery_address: str
    completed_at: datetime
    delivery_fee: Decimal
    rating: Optional[int] = None


class DeliveryEarningsResponse(BaseModel):
    """配達員売上統計"""
    period: str
    total_earnings: Decimal
    total_deliveries: int
    average_rating: Optional[Decimal] = None
    daily_earnings: List[dict] = []
    weekly_summary: List[dict] = []


# ===== 出店者用スキーマ =====

class RestaurantMenuResponse(BaseModel):
    id: UUID
    vendor_id: UUID
    category_id: Optional[UUID] = None
    name: str
    description: Optional[str] = None
    price: Decimal
    image_url: Optional[str] = None
    is_available: bool
    stock_status: str
    allergens: Optional[dict] = None
    preparation_time: Optional[int] = None
    calories: Optional[int] = None
    display_order: int
    created_at: datetime
    updated_at: datetime
    category: Optional[dict] = None
    
    class Config:
        from_attributes = True


class RestaurantMenuCreate(BaseModel):
    category_id: Optional[UUID] = None
    name: str
    description: Optional[str] = None
    price: Decimal
    image_url: Optional[str] = None
    is_available: bool = True
    stock_status: str = "in_stock"
    allergens: Optional[dict] = None
    preparation_time: Optional[int] = None
    calories: Optional[int] = None
    display_order: int = 0


class RestaurantMenuUpdate(BaseModel):
    category_id: Optional[UUID] = None
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = None
    image_url: Optional[str] = None
    is_available: Optional[bool] = None
    stock_status: Optional[str] = None
    allergens: Optional[dict] = None
    preparation_time: Optional[int] = None
    calories: Optional[int] = None
    display_order: Optional[int] = None


class MenuCategoryResponse(BaseModel):
    id: UUID
    vendor_id: UUID
    name: str
    display_order: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class MenuCategoryCreate(BaseModel):
    name: str
    display_order: int = 0


class RestaurantDashboardResponse(BaseModel):
    """出店者ダッシュボード"""
    operating_status: str  # open, preparing, closed
    today_orders: int
    today_sales: Decimal
    average_rating: Optional[Decimal] = None
    active_orders: List[OrderResponse] = []
    new_orders: List[OrderResponse] = []


class RestaurantOrderStatusUpdate(BaseModel):
    status: str
    estimated_preparation_time: Optional[int] = None


class RestaurantSalesStatsResponse(BaseModel):
    """出店者売上統計"""
    period: str
    total_sales: Decimal
    order_count: int
    average_order_value: Optional[Decimal] = None
    average_rating: Optional[Decimal] = None
    platform_fee: Decimal
    net_sales: Decimal
    popular_menus: List[dict] = []
    daily_sales: List[dict] = []


class RestaurantReviewResponse(BaseModel):
    id: UUID
    vendor_id: UUID
    order_id: UUID
    user_id: Optional[UUID] = None
    rating: int
    comment: Optional[str] = None
    reply: Optional[str] = None
    replied_at: Optional[datetime] = None
    created_at: datetime
    user: Optional[EmployeeResponse] = None
    
    class Config:
        from_attributes = True


class RestaurantReviewReply(BaseModel):
    reply: str

