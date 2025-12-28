from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, extract
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime

from app.db.database import get_db
from app.models.models import (
    Order, Employee, Company, Department, 
    SubsidyUsage, BentoMenu, Vendor
)
from app.schemas.schemas import (
    OrderResponse, 
    OrderUpdate,
    EmployeeResponse,
    EmployeeUpdate,
    EmployeeCreate,
    DepartmentResponse,
    DepartmentCreate,
    DashboardStats,
    SubsidyUsageResponse
)
from app.core.security import get_current_admin, get_password_hash
from app.services.order_service import OrderService

router = APIRouter()


# ===== ダッシュボード =====

@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """管理者ダッシュボード統計"""
    company_id = current_user.company_id
    current_month = datetime.now().strftime("%Y-%m")
    
    # 今月の注文数
    total_orders = db.query(func.count(Order.id)).filter(
        Order.company_id == company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == current_month,
        Order.status != 'cancelled'
    ).scalar() or 0
    
    # 補助金使用額合計
    total_subsidy = db.query(func.sum(Order.company_subsidy)).filter(
        Order.company_id == company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == current_month,
        Order.status != 'cancelled'
    ).scalar() or 0
    
    # 自己負担額合計
    total_self_payment = db.query(func.sum(Order.user_payment)).filter(
        Order.company_id == company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == current_month,
        Order.status != 'cancelled'
    ).scalar() or 0
    
    # 人気メニュー (上位5件)
    from app.models.models import OrderItem
    popular_menus_query = db.query(
        BentoMenu.name,
        func.count(OrderItem.id).label('count')
    ).join(OrderItem).join(Order).filter(
        Order.company_id == company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == current_month
    ).group_by(BentoMenu.id, BentoMenu.name).order_by(
        func.count(OrderItem.id).desc()
    ).limit(5).all()
    
    popular_menus = [{"name": m.name, "count": m.count} for m in popular_menus_query]
    
    # 部署別注文数
    order_by_dept_query = db.query(
        Department.name,
        func.count(Order.id).label('count')
    ).join(Employee).join(Order, Employee.id == Order.employee_id).filter(
        Order.company_id == company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == current_month
    ).group_by(Department.id, Department.name).all()
    
    order_by_department = [{"name": d.name, "count": d.count} for d in order_by_dept_query]
    
    return DashboardStats(
        total_orders_this_month=total_orders,
        total_subsidy_used=total_subsidy,
        total_self_payment=total_self_payment,
        popular_menus=popular_menus,
        order_by_department=order_by_department
    )


# ===== 注文管理 =====

@router.get("/orders", response_model=List[OrderResponse])
async def get_all_orders(
    status: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    employee_id: Optional[UUID] = None,
    department_id: Optional[UUID] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """全注文一覧を取得（管理者用）"""
    query = db.query(Order).options(
        joinedload(Order.items),
        joinedload(Order.vendor),
        joinedload(Order.employee)
    ).filter(Order.company_id == current_user.company_id)
    
    if status:
        query = query.filter(Order.status == status)
    
    if from_date:
        query = query.filter(Order.delivery_date >= from_date)
    
    if to_date:
        query = query.filter(Order.delivery_date <= to_date)
    
    if employee_id:
        query = query.filter(Order.employee_id == employee_id)
    
    if department_id:
        query = query.join(Employee).filter(Employee.department_id == department_id)
    
    orders = query.order_by(Order.created_at.desc()).offset(skip).limit(limit).all()
    return orders


@router.put("/orders/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: UUID,
    order_update: OrderUpdate,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """注文ステータスを更新"""
    order_service = OrderService(db)
    
    try:
        order = order_service.update_order_status(order_id, order_update.status)
        
        order = db.query(Order).options(
            joinedload(Order.items),
            joinedload(Order.vendor)
        ).filter(Order.id == order.id).first()
        
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ===== 従業員管理 =====

@router.get("/employees", response_model=List[EmployeeResponse])
async def get_employees(
    department_id: Optional[UUID] = None,
    role: Optional[str] = None,
    active_only: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """従業員一覧を取得"""
    query = db.query(Employee).options(
        joinedload(Employee.department)
    ).filter(Employee.company_id == current_user.company_id)
    
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    
    if role:
        query = query.filter(Employee.role == role)
    
    if active_only:
        query = query.filter(Employee.is_active == True)
    
    employees = query.offset(skip).limit(limit).all()
    return employees


@router.post("/employees", response_model=EmployeeResponse)
async def create_employee(
    employee_data: EmployeeCreate,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """従業員を作成"""
    # メールアドレスの重複チェック
    existing = db.query(Employee).filter(Employee.email == employee_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="このメールアドレスは既に登録されています")
    
    employee = Employee(
        company_id=current_user.company_id,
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


@router.put("/employees/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: UUID,
    employee_data: EmployeeUpdate,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """従業員を更新"""
    employee = db.query(Employee).filter(
        Employee.id == employee_id,
        Employee.company_id == current_user.company_id
    ).first()
    
    if not employee:
        raise HTTPException(status_code=404, detail="従業員が見つかりません")
    
    update_data = employee_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(employee, field, value)
    
    db.commit()
    db.refresh(employee)
    
    return employee


@router.get("/employees/{employee_id}/subsidy", response_model=List[SubsidyUsageResponse])
async def get_employee_subsidy_history(
    employee_id: UUID,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """従業員の補助金使用履歴を取得"""
    employee = db.query(Employee).filter(
        Employee.id == employee_id,
        Employee.company_id == current_user.company_id
    ).first()
    
    if not employee:
        raise HTTPException(status_code=404, detail="従業員が見つかりません")
    
    usages = db.query(SubsidyUsage).filter(
        SubsidyUsage.employee_id == employee_id
    ).order_by(SubsidyUsage.year_month.desc()).limit(12).all()
    
    return usages


# ===== 部署管理 =====

@router.get("/departments", response_model=List[DepartmentResponse])
async def get_departments(
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """部署一覧を取得"""
    departments = db.query(Department).filter(
        Department.company_id == current_user.company_id
    ).all()
    return departments


@router.post("/departments", response_model=DepartmentResponse)
async def create_department(
    department_data: DepartmentCreate,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """部署を作成"""
    department = Department(
        company_id=current_user.company_id,
        name=department_data.name
    )
    
    db.add(department)
    db.commit()
    db.refresh(department)
    
    return department


# ===== レポート =====

@router.get("/reports/monthly")
async def get_monthly_report(
    year: int,
    month: int,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """月次レポートを取得"""
    year_month = f"{year:04d}-{month:02d}"
    
    # 注文データ集計
    orders = db.query(Order).filter(
        Order.company_id == current_user.company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == year_month,
        Order.status != 'cancelled'
    ).all()
    
    total_orders = len(orders)
    total_amount = sum(o.total_amount for o in orders)
    total_subsidy = sum(o.company_subsidy or o.subsidy_used or 0 for o in orders)
    total_self_payment = sum(o.user_payment or o.self_payment or 0 for o in orders)
    
    # 従業員別集計
    employee_stats = db.query(
        Employee.full_name,
        func.count(Order.id).label('order_count'),
        func.sum(Order.total_amount).label('total'),
        func.sum(Order.company_subsidy).label('subsidy'),
        func.sum(Order.user_payment).label('self_payment')
    ).join(Order).filter(
        Order.company_id == current_user.company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == year_month,
        Order.status != 'cancelled'
    ).group_by(Employee.id, Employee.full_name).all()
    
    return {
        "year_month": year_month,
        "summary": {
            "total_orders": total_orders,
            "total_amount": total_amount,
            "total_subsidy": total_subsidy,
            "total_self_payment": total_self_payment
        },
        "by_employee": [
            {
                "name": e.full_name,
                "order_count": e.order_count,
                "total": e.total or 0,
                "subsidy": e.subsidy or 0,
                "self_payment": (e.user_payment or e.self_payment or 0)
            }
            for e in employee_stats
        ]
    }


@router.get("/reports/export/excel")
async def export_orders_excel(
    year: int,
    month: int,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """注文データをExcelでエクスポート（経理用）"""
    from fastapi.responses import StreamingResponse
    from io import BytesIO
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="Excelエクスポートにはopenpyxlが必要です。pip install openpyxl を実行してください。"
        )
    
    year_month = f"{year:04d}-{month:02d}"
    
    orders = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.vendor),
        joinedload(Order.items)
    ).filter(
        Order.company_id == current_user.company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == year_month
    ).order_by(Order.created_at).all()
    
    # Excelワークブックを作成
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"注文データ_{year_month}"
    
    # ヘッダー行
    headers = [
        '注文番号', '従業員名', '部署', '店舗名', '配達日', '配達時間',
        '合計金額', '配送料', '補助金使用', '自己負担', 'ステータス', '注文日時'
    ]
    
    # ヘッダーのスタイル
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # データ行
    for row_num, order in enumerate(orders, 2):
        ws.cell(row=row_num, column=1, value=order.order_number)
        ws.cell(row=row_num, column=2, value=order.employee.full_name if order.employee else '')
        ws.cell(row=row_num, column=3, value=order.employee.department.name if order.employee and order.employee.department else '')
        ws.cell(row=row_num, column=4, value=order.vendor.name if order.vendor else '')
        ws.cell(row=row_num, column=5, value=order.delivery_date.strftime("%Y-%m-%d"))
        ws.cell(row=row_num, column=6, value=order.delivery_time.strftime("%H:%M") if order.delivery_time else '')
        ws.cell(row=row_num, column=7, value=order.total_amount)
        ws.cell(row=row_num, column=8, value=order.delivery_fee or 0)
        ws.cell(row=row_num, column=9, value=order.company_subsidy or order.subsidy_used or 0)
        ws.cell(row=row_num, column=10, value=order.user_payment or order.self_payment or 0)
        ws.cell(row=row_num, column=11, value=order.status)
        ws.cell(row=row_num, column=12, value=order.created_at.strftime("%Y-%m-%d %H:%M:%S") if order.created_at else '')
    
    # 列幅の自動調整
    for col_num in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_num)].width = 15
    
    # 合計行を追加
    total_row = len(orders) + 3
    ws.cell(row=total_row, column=6, value="合計").font = Font(bold=True)
    ws.cell(row=total_row, column=7, value=sum(o.total_amount for o in orders))
    ws.cell(row=total_row, column=8, value=sum(o.delivery_fee or 0 for o in orders))
    ws.cell(row=total_row, column=9, value=sum(o.company_subsidy or o.subsidy_used or 0 for o in orders))
    ws.cell(row=total_row, column=10, value=sum(o.user_payment or o.self_payment or 0 for o in orders))
    
    # メモリに保存
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=orders_{year_month}.xlsx"
        }
    )


@router.get("/reports/export/csv")
async def export_orders_csv(
    year: int,
    month: int,
    current_user: Employee = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """注文データをCSVでエクスポート（互換性のため残す）"""
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    year_month = f"{year:04d}-{month:02d}"
    
    orders = db.query(Order).options(
        joinedload(Order.employee),
        joinedload(Order.vendor),
        joinedload(Order.items)
    ).filter(
        Order.company_id == current_user.company_id,
        func.to_char(Order.created_at, 'YYYY-MM') == year_month
    ).order_by(Order.created_at).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # ヘッダー
    writer.writerow([
        '注文番号', '従業員名', '店舗名', '配達日', '配達時間',
        '合計金額', '補助金使用', '自己負担', 'ステータス', '注文日時'
    ])
    
    # データ
    for order in orders:
        writer.writerow([
            order.order_number,
            order.employee.full_name if order.employee else '',
            order.vendor.name if order.vendor else '',
            order.delivery_date.isoformat(),
            order.delivery_time.isoformat() if order.delivery_time else '',
            order.total_amount,
            order.company_subsidy or order.subsidy_used or 0,
            order.user_payment or order.self_payment or 0,
            order.status,
            order.created_at.isoformat() if order.created_at else ''
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=orders_{year_month}.csv"
        }
    )

