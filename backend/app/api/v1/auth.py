from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.db.database import get_db
from app.models.models import Employee
from app.schemas.schemas import Token, EmployeeResponse, EmployeeCreate, EmployeeWithSubsidy
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    get_current_user
)
from app.core.config import settings
from app.services.subsidy_service import SubsidyService

router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """ログイン"""
    user = db.query(Employee).filter(Employee.email == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="メールアドレスまたはパスワードが正しくありません",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="アカウントが無効です"
        )
    
    access_token = create_access_token(
        data={
            "sub": user.email,
            "company_id": str(user.company_id),
            "role": user.role
        },
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=EmployeeWithSubsidy)
async def get_current_user_info(
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """現在のユーザー情報を取得"""
    subsidy_service = SubsidyService(db)
    usage = subsidy_service.get_or_create_monthly_subsidy(
        current_user.id, current_user.company_id
    )
    
    return EmployeeWithSubsidy(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        employee_number=current_user.employee_number,
        role=current_user.role,
        company_id=current_user.company_id,
        department_id=current_user.department_id,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        department=current_user.department,
        subsidy_remaining=usage.remaining_amount,
        subsidy_used=usage.used_amount,
        subsidy_total=usage.total_subsidy_amount
    )


@router.post("/register", response_model=EmployeeResponse)
async def register_employee(
    employee_data: EmployeeCreate,
    db: Session = Depends(get_db)
):
    """新規従業員登録"""
    # メールアドレスの重複チェック
    existing = db.query(Employee).filter(Employee.email == employee_data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="このメールアドレスは既に登録されています"
        )
    
    # 従業員を作成
    employee = Employee(
        company_id=employee_data.company_id,
        department_id=employee_data.department_id,
        email=employee_data.email,
        hashed_password=get_password_hash(employee_data.password),
        full_name=employee_data.full_name,
        employee_number=employee_data.employee_number,
        role=employee_data.role
    )
    
    db.add(employee)
    db.commit()
    db.refresh(employee)
    
    return employee


@router.put("/password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """パスワード変更"""
    if not verify_password(current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="現在のパスワードが正しくありません"
        )
    
    current_user.hashed_password = get_password_hash(new_password)
    db.commit()
    
    return {"message": "パスワードを変更しました"}

