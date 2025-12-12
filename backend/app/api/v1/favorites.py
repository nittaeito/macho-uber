from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from uuid import UUID

from app.db.database import get_db
from app.models.models import Favorite, BentoMenu, Employee
from app.schemas.schemas import FavoriteResponse, FavoriteCreate
from app.core.security import get_current_user

router = APIRouter()


@router.get("/", response_model=List[FavoriteResponse])
async def get_my_favorites(
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """お気に入り一覧を取得"""
    favorites = db.query(Favorite).options(
        joinedload(Favorite.bento_menu).joinedload(BentoMenu.vendor)
    ).filter(Favorite.employee_id == current_user.id).all()
    
    return favorites


@router.post("/", response_model=FavoriteResponse)
async def add_favorite(
    favorite_data: FavoriteCreate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """お気に入りに追加"""
    # メニューの存在確認
    menu = db.query(BentoMenu).filter(BentoMenu.id == favorite_data.bento_menu_id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    
    # 既にお気に入りに登録されているかチェック
    existing = db.query(Favorite).filter(
        Favorite.employee_id == current_user.id,
        Favorite.bento_menu_id == favorite_data.bento_menu_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="既にお気に入りに登録されています")
    
    favorite = Favorite(
        employee_id=current_user.id,
        bento_menu_id=favorite_data.bento_menu_id
    )
    
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    
    # リレーションをロード
    favorite = db.query(Favorite).options(
        joinedload(Favorite.bento_menu).joinedload(BentoMenu.vendor)
    ).filter(Favorite.id == favorite.id).first()
    
    return favorite


@router.delete("/{menu_id}")
async def remove_favorite(
    menu_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """お気に入りから削除"""
    favorite = db.query(Favorite).filter(
        Favorite.employee_id == current_user.id,
        Favorite.bento_menu_id == menu_id
    ).first()
    
    if not favorite:
        raise HTTPException(status_code=404, detail="お気に入りが見つかりません")
    
    db.delete(favorite)
    db.commit()
    
    return {"message": "お気に入りから削除しました"}


@router.post("/toggle/{menu_id}")
async def toggle_favorite(
    menu_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """お気に入りをトグル"""
    existing = db.query(Favorite).filter(
        Favorite.employee_id == current_user.id,
        Favorite.bento_menu_id == menu_id
    ).first()
    
    if existing:
        db.delete(existing)
        db.commit()
        return {"is_favorite": False, "message": "お気に入りから削除しました"}
    else:
        # メニューの存在確認
        menu = db.query(BentoMenu).filter(BentoMenu.id == menu_id).first()
        if not menu:
            raise HTTPException(status_code=404, detail="メニューが見つかりません")
        
        favorite = Favorite(
            employee_id=current_user.id,
            bento_menu_id=menu_id
        )
        db.add(favorite)
        db.commit()
        return {"is_favorite": True, "message": "お気に入りに追加しました"}

