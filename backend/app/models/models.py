from sqlalchemy import (
    Column, String, Integer, Boolean, ForeignKey, 
    Text, Date, Time, DECIMAL, ARRAY, TIMESTAMP, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class Company(Base):
    __tablename__ = "companies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20))
    address = Column(Text)
    postal_code = Column(String(10))
    prefecture = Column(String(20))
    city = Column(String(50))
    building = Column(String(100))
    subsidy_amount = Column(Integer, nullable=False)
    subsidy_reset_day = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employees = relationship("Employee", back_populates="company")
    departments = relationship("Department", back_populates="company")
    orders = relationship("Order", back_populates="company")
    subsidy_usages = relationship("SubsidyUsage", back_populates="company")
    monthly_usages = relationship("MonthlyUsage", back_populates="company")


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
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True)  # MACHOスタッフはNULL可
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    first_name = Column(String(50))
    last_name = Column(String(50))
    employee_number = Column(String(50))
    role = Column(String(20), default="employee")  # employee, admin, accounting（従来のロール）
    user_type = Column(String(20), default="employee")  # employee, company_admin, restaurant_owner, macho_staff
    phone_number = Column(String(20))
    email_verified = Column(Boolean, default=False)
    subscription_started_at = Column(Date)
    subscription_fee = Column(Integer, default=1000)
    avatar_url = Column(Text)
    bio = Column(Text)
    macho_level = Column(Integer, default=1)
    total_orders = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    last_login_at = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    company = relationship("Company", back_populates="employees")
    department = relationship("Department", back_populates="employees")
    orders = relationship("Order", back_populates="employee")
    favorites = relationship("Favorite", back_populates="employee")
    reviews = relationship("Review", back_populates="employee")
    subsidy_usages = relationship("SubsidyUsage", back_populates="employee")
    posts = relationship("Post", back_populates="employee")
    post_likes = relationship("PostLike", back_populates="employee")
    comments = relationship("Comment", back_populates="employee")
    followers = relationship("Follow", foreign_keys="Follow.following_id", back_populates="following")
    following = relationship("Follow", foreign_keys="Follow.follower_id", back_populates="follower")
    monthly_usages = relationship("MonthlyUsage", back_populates="employee")
    company_admin_profile = relationship("CompanyAdminProfile", back_populates="user", uselist=False)
    restaurant_owner_profile = relationship("RestaurantOwnerProfile", back_populates="user", uselist=False)
    macho_staff_profile = relationship("MachoStaffProfile", back_populates="user", uselist=False)
    email_verification_tokens = relationship("EmailVerificationToken", back_populates="user")
    delivery_orders = relationship("DeliveryOrder", foreign_keys="DeliveryOrder.staff_id", back_populates="staff")
    delivery_locations = relationship("DeliveryLocation", back_populates="staff")
    delivery_earnings = relationship("DeliveryEarning", back_populates="staff")
    delivery_ratings_received = relationship("DeliveryRating", foreign_keys="DeliveryRating.staff_id", back_populates="staff")


class Vendor(Base):
    __tablename__ = "vendors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    image_url = Column(Text)
    phone = Column(String(20))
    address = Column(Text)
    postal_code = Column(String(10))
    business_hours = Column(JSONB)
    preparation_time = Column(Integer, default=30)
    min_order_amount = Column(Integer, default=0)
    delivery_fee = Column(Integer, default=0)
    rating = Column(DECIMAL(2, 1), default=0.0)
    is_approved = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    menus = relationship("BentoMenu", back_populates="vendor")
    orders = relationship("Order", back_populates="vendor")
    reviews = relationship("Review", back_populates="vendor")
    menu_categories = relationship("MenuCategory", back_populates="vendor")
    restaurant_menus = relationship("RestaurantMenu", back_populates="vendor")
    operating_hours = relationship("RestaurantOperatingHours", back_populates="vendor")
    sales_stats = relationship("RestaurantSalesStats", back_populates="vendor")
    restaurant_reviews = relationship("RestaurantReview", back_populates="vendor")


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
    delivery_time_slot = Column(String(20))
    delivery_address = Column(Text, nullable=False)
    subtotal = Column(Integer, nullable=False)
    delivery_fee = Column(Integer, default=0)
    total_amount = Column(Integer, nullable=False)
    subsidy_used = Column(Integer, default=0)
    self_payment = Column(Integer, default=0)
    company_subsidy = Column(Integer, default=0)
    user_payment = Column(Integer, default=0)
    status = Column(String(20), default="pending")
    notes = Column(Text)
    ordered_at = Column(TIMESTAMP, server_default=func.now())
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employee = relationship("Employee", back_populates="orders")
    company = relationship("Company", back_populates="orders")
    vendor = relationship("Vendor", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    review = relationship("Review", back_populates="order", uselist=False)
    delivery_order = relationship("DeliveryOrder", back_populates="order", uselist=False)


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


class MonthlyUsage(Base):
    __tablename__ = "monthly_usages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    year_month = Column(String(7), nullable=False)
    total_amount = Column(Integer, default=0)
    order_count = Column(Integer, default=0)
    subscription_fee = Column(Integer, default=1000)
    remaining_budget = Column(Integer, default=7000)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employee = relationship("Employee", back_populates="monthly_usages")
    company = relationship("Company", back_populates="monthly_usages")


class Post(Base):
    __tablename__ = "posts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    image_url = Column(Text)
    likes_count = Column(Integer, default=0)
    comments_count = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    employee = relationship("Employee", back_populates="posts")
    likes = relationship("PostLike", back_populates="post", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")


class PostLike(Base):
    __tablename__ = "post_likes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    post_id = Column(UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    post = relationship("Post", back_populates="likes")
    employee = relationship("Employee", back_populates="post_likes")


class Comment(Base):
    __tablename__ = "comments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    post_id = Column(UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    post = relationship("Post", back_populates="comments")
    employee = relationship("Employee", back_populates="comments")


class CompanyAdminProfile(Base):
    __tablename__ = "company_admin_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), unique=True, nullable=False)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    is_primary_admin = Column(Boolean, default=False)
    permissions = Column(JSONB)  # 詳細権限設定
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    user = relationship("Employee", back_populates="company_admin_profile")
    company = relationship("Company")


class RestaurantOwnerProfile(Base):
    __tablename__ = "restaurant_owner_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), unique=True, nullable=False)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True)
    business_license_number = Column(String(100))
    license_verification_status = Column(String(20), default="pending")  # pending, verified, rejected
    bank_account_info = Column(JSONB)  # 暗号化推奨
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    user = relationship("Employee", back_populates="restaurant_owner_profile")
    vendor = relationship("Vendor")


class MachoStaffProfile(Base):
    __tablename__ = "macho_staff_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), unique=True, nullable=False)
    staff_type = Column(String(20), default="delivery")  # delivery, admin, both
    permissions = Column(JSONB)  # 詳細権限設定
    delivery_areas = Column(JSONB)  # 配達可能エリア
    is_available = Column(Boolean, default=True)
    rating = Column(DECIMAL(3, 2), default=0.0)
    total_deliveries = Column(Integer, default=0)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    user = relationship("Employee", back_populates="macho_staff_profile")


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(255), unique=True, nullable=False)
    expires_at = Column(TIMESTAMP, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    user = relationship("Employee", back_populates="email_verification_tokens")


class Follow(Base):
    __tablename__ = "follows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    follower_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    following_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    follower = relationship("Employee", foreign_keys=[follower_id], back_populates="following")
    following = relationship("Employee", foreign_keys=[following_id], back_populates="followers")


# ===== 配達員用モデル =====

class DeliveryOrder(Base):
    __tablename__ = "delivery_orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    
    status = Column(String(20), default="pending")  # pending, accepted, picking_up, at_restaurant, picked_up, delivering, at_destination, completed, cancelled
    
    accepted_at = Column(TIMESTAMP)
    picked_up_at = Column(TIMESTAMP)
    delivered_at = Column(TIMESTAMP)
    
    pickup_location = Column(JSONB)
    delivery_location = Column(JSONB)
    delivery_fee = Column(DECIMAL(10, 2), default=0)
    delivery_distance = Column(DECIMAL(10, 2))
    estimated_time = Column(Integer)  # 分
    
    delivery_method = Column(String(20), default="hand_to_hand")  # hand_to_hand, contactless
    pickup_photo_url = Column(Text)
    delivery_photo_url = Column(Text)
    delivery_notes = Column(Text)
    
    rating = Column(Integer)  # 1-5
    review_comment = Column(Text)
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    order = relationship("Order", back_populates="delivery_order")
    staff = relationship("Employee", foreign_keys=[staff_id], back_populates="delivery_orders")
    locations = relationship("DeliveryLocation", back_populates="delivery_order", cascade="all, delete-orphan")
    earnings = relationship("DeliveryEarning", back_populates="delivery_order")
    rating_record = relationship("DeliveryRating", back_populates="delivery_order", uselist=False)


class DeliveryLocation(Base):
    __tablename__ = "delivery_locations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_order_id = Column(UUID(as_uuid=True), ForeignKey("delivery_orders.id", ondelete="CASCADE"), nullable=False)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    latitude = Column(DECIMAL(10, 8))
    longitude = Column(DECIMAL(11, 8))
    accuracy = Column(DECIMAL(10, 2))
    recorded_at = Column(TIMESTAMP, server_default=func.now())
    
    delivery_order = relationship("DeliveryOrder", back_populates="locations")
    staff = relationship("Employee", back_populates="delivery_locations")


class DeliveryEarning(Base):
    __tablename__ = "delivery_earnings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    delivery_order_id = Column(UUID(as_uuid=True), ForeignKey("delivery_orders.id", ondelete="SET NULL"), nullable=True)
    amount = Column(DECIMAL(10, 2), nullable=False)
    earned_at = Column(TIMESTAMP, nullable=False)
    
    withdrawal_status = Column(String(20), default="pending")  # pending, requested, processed
    withdrawal_requested_at = Column(TIMESTAMP)
    withdrawal_processed_at = Column(TIMESTAMP)
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    staff = relationship("Employee", back_populates="delivery_earnings")
    delivery_order = relationship("DeliveryOrder", back_populates="earnings")


class DeliveryRating(Base):
    __tablename__ = "delivery_ratings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_order_id = Column(UUID(as_uuid=True), ForeignKey("delivery_orders.id", ondelete="CASCADE"), nullable=False, unique=True)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    rated_by = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    rating = Column(Integer, nullable=False)  # 1-5
    comment = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    delivery_order = relationship("DeliveryOrder", back_populates="rating_record")
    staff = relationship("Employee", foreign_keys=[staff_id], back_populates="delivery_ratings_received")
    rater = relationship("Employee", foreign_keys=[rated_by])


# ===== 出店者用モデル =====

class MenuCategory(Base):
    __tablename__ = "menu_categories"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    display_order = Column(Integer, default=0)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    vendor = relationship("Vendor", back_populates="menu_categories")
    menus = relationship("RestaurantMenu", back_populates="category")


class RestaurantMenu(Base):
    __tablename__ = "restaurant_menus"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    category_id = Column(UUID(as_uuid=True), ForeignKey("menu_categories.id", ondelete="SET NULL"), nullable=True)
    
    name = Column(String(200), nullable=False)
    description = Column(Text)
    price = Column(DECIMAL(10, 2), nullable=False)
    image_url = Column(Text)
    
    is_available = Column(Boolean, default=True)
    stock_status = Column(String(20), default="in_stock")  # in_stock, out_of_stock, limited
    
    allergens = Column(JSONB)
    
    preparation_time = Column(Integer)  # 分
    calories = Column(Integer)
    
    display_order = Column(Integer, default=0)
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    vendor = relationship("Vendor", back_populates="restaurant_menus")
    category = relationship("MenuCategory", back_populates="menus")


class RestaurantOperatingHours(Base):
    __tablename__ = "restaurant_operating_hours"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    day_of_week = Column(Integer, nullable=False)  # 0-6 (0=日曜)
    open_time = Column(Time)
    close_time = Column(Time)
    is_closed = Column(Boolean, default=False)
    
    vendor = relationship("Vendor", back_populates="operating_hours")
    
    __table_args__ = (UniqueConstraint('vendor_id', 'day_of_week', name='unique_vendor_day'),)


class RestaurantSalesStats(Base):
    __tablename__ = "restaurant_sales_stats"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False)
    
    total_orders = Column(Integer, default=0)
    completed_orders = Column(Integer, default=0)
    cancelled_orders = Column(Integer, default=0)
    
    gross_sales = Column(DECIMAL(10, 2), default=0)
    platform_fee = Column(DECIMAL(10, 2), default=0)
    net_sales = Column(DECIMAL(10, 2), default=0)
    
    average_order_value = Column(DECIMAL(10, 2))
    average_rating = Column(DECIMAL(3, 2))
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    vendor = relationship("Vendor", back_populates="sales_stats")


class RestaurantReview(Base):
    __tablename__ = "restaurant_reviews"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    
    rating = Column(Integer, nullable=False)  # 1-5
    comment = Column(Text)
    
    reply = Column(Text)
    replied_at = Column(TIMESTAMP)
    replied_by = Column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    vendor = relationship("Vendor", back_populates="restaurant_reviews")
    order = relationship("Order")
    user = relationship("Employee", foreign_keys=[user_id])
    replier = relationship("Employee", foreign_keys=[replied_by])

