from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from uuid import UUID

from app.db.database import get_db
from app.models.models import BentoMenu, Vendor, Favorite, Employee
from app.schemas.schemas import (
    BentoMenuResponse, 
    BentoMenuWithFavorite,
    VendorResponse,
    BentoMenuCreate,
    BentoMenuUpdate
)
from app.core.security import get_current_user, get_current_admin

router = APIRouter()


@router.get("/menus", response_model=List[BentoMenuWithFavorite])
async def get_menus(
    category: Optional[str] = None,
    vendor_id: Optional[UUID] = None,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    search: Optional[str] = None,
    available_only: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """弁当メニュー一覧を取得"""
    query = db.query(BentoMenu).options(joinedload(BentoMenu.vendor))
    
    if available_only:
        query = query.filter(BentoMenu.is_available == True)
    
    if category:
        query = query.filter(BentoMenu.category == category)
    
    if vendor_id:
        query = query.filter(BentoMenu.vendor_id == vendor_id)
    
    if min_price is not None:
        query = query.filter(BentoMenu.price >= min_price)
    
    if max_price is not None:
        query = query.filter(BentoMenu.price <= max_price)
    
    if search:
        query = query.filter(
            BentoMenu.name.ilike(f"%{search}%") | 
            BentoMenu.description.ilike(f"%{search}%")
        )
    
    menus = query.offset(skip).limit(limit).all()
    
    # お気に入り情報を取得
    favorite_menu_ids = set(
        f.bento_menu_id for f in db.query(Favorite).filter(
            Favorite.employee_id == current_user.id
        ).all()
    )
    
    result = []
    for menu in menus:
        menu_data = BentoMenuWithFavorite(
            id=menu.id,
            vendor_id=menu.vendor_id,
            name=menu.name,
            description=menu.description,
            image_url=menu.image_url,
            price=menu.price,
            category=menu.category,
            allergens=menu.allergens or [],
            calories=menu.calories,
            available_days=menu.available_days or [1, 2, 3, 4, 5],
            is_available=menu.is_available,
            created_at=menu.created_at,
            vendor=menu.vendor,
            is_favorite=menu.id in favorite_menu_ids
        )
        result.append(menu_data)
    
    return result


@router.get("/menus/{menu_id}", response_model=BentoMenuWithFavorite)
async def get_menu(
    menu_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """弁当メニュー詳細を取得"""
    menu = db.query(BentoMenu).options(
        joinedload(BentoMenu.vendor)
    ).filter(BentoMenu.id == menu_id).first()
    
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    is_favorite = db.query(Favorite).filter(
        Favorite.employee_id == current_user.id,
        Favorite.bento_menu_id == menu_id
    ).first() is not None
    
    return BentoMenuWithFavorite(
        id=menu.id,
        vendor_id=menu.vendor_id,
        name=menu.name,
        description=menu.description,
        image_url=menu.image_url,
        price=menu.price,
        category=menu.category,
        allergens=menu.allergens or [],
        calories=menu.calories,
        available_days=menu.available_days or [1, 2, 3, 4, 5],
        is_available=menu.is_available,
        created_at=menu.created_at,
        vendor=menu.vendor,
        is_favorite=is_favorite
    )


@router.get("/vendors", response_model=List[VendorResponse])
async def get_vendors(
    active_only: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """弁当店一覧を取得"""
    query = db.query(Vendor)
    
    if active_only:
        query = query.filter(Vendor.is_active == True)
    
    vendors = query.offset(skip).limit(limit).all()
    return vendors


@router.get("/vendors/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: UUID,
    db: Session = Depends(get_db)
):
    """弁当店詳細を取得"""
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    
    if not vendor:
        raise HTTPException(status_code=404, detail="店舗が見つかりません")
    
    return vendor


@router.get("/vendors/{vendor_id}/menus", response_model=List[BentoMenuResponse])
async def get_vendor_menus(
    vendor_id: UUID,
    available_only: bool = True,
    db: Session = Depends(get_db)
):
    """店舗のメニュー一覧を取得"""
    query = db.query(BentoMenu).filter(BentoMenu.vendor_id == vendor_id)
    
    if available_only:
        query = query.filter(BentoMenu.is_available == True)
    
    return query.all()


@router.get("/categories")
async def get_categories(db: Session = Depends(get_db)):
    """カテゴリ一覧を取得"""
    categories = db.query(BentoMenu.category).distinct().filter(
        BentoMenu.category.isnot(None)
    ).all()
    return [c[0] for c in categories if c[0]]


# ===== 管理者用エンドポイント =====

@router.post("/menus", response_model=BentoMenuResponse)
async def create_menu(
    menu_data: BentoMenuCreate,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """メニューを作成（管理者用）"""
    menu = BentoMenu(**menu_data.model_dump())
    db.add(menu)
    db.commit()
    db.refresh(menu)
    return menu


@router.put("/menus/{menu_id}", response_model=BentoMenuResponse)
async def update_menu(
    menu_id: UUID,
    menu_data: BentoMenuUpdate,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """メニューを更新（管理者用）"""
    menu = db.query(BentoMenu).filter(BentoMenu.id == menu_id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    update_data = menu_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(menu, field, value)
    
    db.commit()
    db.refresh(menu)
    return menu


@router.delete("/menus/{menu_id}")
async def delete_menu(
    menu_id: UUID,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """メニューを削除（管理者用）"""
    menu = db.query(BentoMenu).filter(BentoMenu.id == menu_id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    db.delete(menu)
    db.commit()
    return {"message": "メニューを削除しました"}

