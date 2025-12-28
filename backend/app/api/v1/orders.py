from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from uuid import UUID
from datetime import date

from app.db.database import get_db
from app.models.models import Order, Employee
from app.schemas.schemas import (
    OrderCreate, 
    OrderResponse, 
    OrderUpdate,
    SubsidyCalculation,
    WeeklyOrderCreate
)
from app.core.security import get_current_user
from app.services.order_service import OrderService
from app.services.subsidy_service import SubsidyService

router = APIRouter()


@router.post("/", response_model=OrderResponse)
async def create_order(
    order_data: OrderCreate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """注文を作成（通常の注文）"""
    order_service = OrderService(db)
    
    try:
        order = order_service.create_order(
            employee_id=current_user.id,
            company_id=current_user.company_id,
            order_data=order_data
        )
        
        # リレーションをロード
        db.refresh(order)
        order = db.query(Order).options(
            joinedload(Order.items),
            joinedload(Order.vendor)
        ).filter(Order.id == order.id).first()
        
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/weekly", response_model=List[OrderResponse])
async def create_weekly_orders(
    weekly_order_data: WeeklyOrderCreate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """翌週（月〜金）5日分の注文を一度に作成（金曜日のみ可能）"""
    order_service = OrderService(db)
    
    try:
        orders = order_service.create_weekly_orders(
            employee_id=current_user.id,
            company_id=current_user.company_id,
            weekly_order_data=weekly_order_data
        )
        
        # リレーションをロード
        order_ids = [order.id for order in orders]
        orders = db.query(Order).options(
            joinedload(Order.items),
            joinedload(Order.vendor)
        ).filter(Order.id.in_(order_ids)).order_by(Order.delivery_date).all()
        
        return orders
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[OrderResponse])
async def get_my_orders(
    status: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """自分の注文一覧を取得"""
    query = db.query(Order).options(
        joinedload(Order.items),
        joinedload(Order.vendor)
    ).filter(Order.employee_id == current_user.id)
    
    if status:
        query = query.filter(Order.status == status)
    
    if from_date:
        query = query.filter(Order.delivery_date >= from_date)
    
    if to_date:
        query = query.filter(Order.delivery_date <= to_date)
    
    orders = query.order_by(Order.created_at.desc()).offset(skip).limit(limit).all()
    return orders


@router.get("/calculate", response_model=SubsidyCalculation)
async def calculate_payment(
    total_amount: int,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """支払い金額を事前計算"""
    subsidy_service = SubsidyService(db)
    return subsidy_service.calculate_order_payment(
        current_user.id,
        current_user.company_id,
        total_amount
    )


@router.get("/weekly/check")
async def check_weekly_order_availability(
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """週次注文の可否をチェック（金曜日かどうか、翌週の日付を返す）"""
    order_service = OrderService(db)
    is_friday = order_service.is_friday()
    next_week_dates = order_service.get_next_week_dates() if is_friday else []
    
    return {
        "can_order": is_friday,
        "message": "金曜日のみ翌週分の事前注文が可能です" if not is_friday else "翌週分の注文が可能です",
        "next_week_dates": [d.isoformat() for d in next_week_dates],
        "today": datetime.now().date().isoformat()
    }


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """注文詳細を取得"""
    order = db.query(Order).options(
        joinedload(Order.items),
        joinedload(Order.vendor)
    ).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    # 自分の注文か、管理者かをチェック
    if order.employee_id != current_user.id and current_user.role not in ["admin", "accounting"]:
        raise HTTPException(status_code=403, detail="この注文にアクセスする権限がありません")
    
    return order


@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """注文をキャンセル"""
    order_service = OrderService(db)
    
    try:
        order = order_service.cancel_order(order_id, current_user.id)
        
        # リレーションをロード
        order = db.query(Order).options(
            joinedload(Order.items),
            joinedload(Order.vendor)
        ).filter(Order.id == order.id).first()
        
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{order_id}/reorder", response_model=OrderResponse)
async def reorder(
    order_id: UUID,
    delivery_date: date,
    delivery_time: str,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """過去の注文を再注文"""
    from datetime import datetime
    
    # 元の注文を取得
    original_order = db.query(Order).options(
        joinedload(Order.items)
    ).filter(
        Order.id == order_id,
        Order.employee_id == current_user.id
    ).first()
    
    if not original_order:
        raise HTTPException(status_code=404, detail="注文が見つかりません")
    
    # 新しい注文データを作成
    from app.schemas.schemas import OrderItemCreate
    items = [
        OrderItemCreate(
            bento_menu_id=item.bento_menu_id,
            quantity=item.quantity
        )
        for item in original_order.items
    ]
    
    order_data = OrderCreate(
        vendor_id=original_order.vendor_id,
        delivery_date=delivery_date,
        delivery_time=datetime.strptime(delivery_time, "%H:%M").time(),
        delivery_address=original_order.delivery_address,
        notes=original_order.notes,
        items=items
    )
    
    order_service = OrderService(db)
    
    try:
        order = order_service.create_order(
            employee_id=current_user.id,
            company_id=current_user.company_id,
            order_data=order_data
        )
        
        # リレーションをロード
        order = db.query(Order).options(
            joinedload(Order.items),
            joinedload(Order.vendor)
        ).filter(Order.id == order.id).first()
        
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

