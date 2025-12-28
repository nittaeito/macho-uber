from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta, date

from app.db.database import get_db
from app.models.models import Employee
from app.schemas.schemas import (
    Token, EmployeeResponse, EmployeeCreate, EmployeeWithSubsidy,
    RegisterRequest, BudgetInfoResponse, MachoLevelInfoResponse
)
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    get_current_user
)
from app.core.config import settings
from app.services.subsidy_service import SubsidyService
from app.services.company_service import CompanyService
from app.services.monthly_budget_service import MonthlyBudgetService
from app.services.macho_level_service import MachoLevelService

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
    
    # 最終ログイン時刻を更新
    from datetime import datetime
    user.last_login_at = datetime.now()
    db.commit()
    
    access_token = create_access_token(
        data={
            "sub": user.email,
            "company_id": str(user.company_id) if user.company_id else None,
            "role": user.role,
            "user_type": user.user_type or "employee"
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
    # company_idがNULLのユーザー（MACHOスタッフ等）の場合は補助金情報を0で返す
    if current_user.company_id is None:
        return EmployeeWithSubsidy(
            id=current_user.id,
            email=current_user.email,
            full_name=current_user.full_name,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
            employee_number=current_user.employee_number,
            role=current_user.role,
            user_type=current_user.user_type or "employee",
            company_id=None,
            department_id=current_user.department_id,
            macho_level=current_user.macho_level,
            total_orders=current_user.total_orders,
            avatar_url=current_user.avatar_url,
            bio=current_user.bio,
            is_active=current_user.is_active,
            created_at=current_user.created_at,
            department=current_user.department,
            subsidy_remaining=0,
            subsidy_used=0,
            subsidy_total=0
        )
    
    subsidy_service = SubsidyService(db)
    usage = subsidy_service.get_or_create_monthly_subsidy(
        current_user.id, current_user.company_id
    )
    
    return EmployeeWithSubsidy(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        employee_number=current_user.employee_number,
        role=current_user.role,
        user_type=current_user.user_type or "employee",
        company_id=current_user.company_id,
        department_id=current_user.department_id,
        macho_level=current_user.macho_level,
        total_orders=current_user.total_orders,
        avatar_url=current_user.avatar_url,
        bio=current_user.bio,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        department=current_user.department,
        subsidy_remaining=usage.remaining_amount,
        subsidy_used=usage.used_amount,
        subsidy_total=usage.total_subsidy_amount
    )


@router.get("/budget", response_model=BudgetInfoResponse)
async def get_budget_info(
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """月次予算情報を取得（食事権として表示用）"""
    # company_idがNULLのユーザー（MACHOスタッフ等）の場合はエラーを返す
    if current_user.company_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="このアカウントには予算情報がありません"
        )
    
    budget_service = MonthlyBudgetService(db)
    budget_info = budget_service.get_budget_info(current_user.id, current_user.company_id)
    return BudgetInfoResponse(**budget_info)


@router.get("/macho-level", response_model=MachoLevelInfoResponse)
async def get_macho_level_info(
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """マッチョレベル情報を取得"""
    macho_service = MachoLevelService(db)
    level_info = macho_service.get_level_info(current_user.id)
    return MachoLevelInfoResponse(**level_info)


@router.post("/register", response_model=EmployeeResponse)
async def register_employee(
    register_data: RegisterRequest,
    db: Session = Depends(get_db)
):
    """新規従業員登録（企業コード検証付き）"""
    # 企業コードを検証
    company = CompanyService.verify_company_code(db, register_data.company_code)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="無効な企業コードです"
        )
    
    if not company.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="この企業は無効です"
        )
    
    # メールアドレスの重複チェック
    existing = db.query(Employee).filter(Employee.email == register_data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="このメールアドレスは既に登録されています"
        )
    
    # 従業員を作成
    employee = Employee(
        company_id=company.id,
        email=register_data.email,
        hashed_password=get_password_hash(register_data.password),
        full_name=register_data.full_name,
        first_name=register_data.first_name,
        last_name=register_data.last_name,
        employee_number=register_data.employee_number,
        role="employee",
        subscription_started_at=date.today(),
        subscription_fee=1000,
        macho_level=1,
        total_orders=0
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

