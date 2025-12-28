'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/auth-store'
import { adminApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice, formatDate } from '@/lib/utils'
import { 
  BarChart3,
  Users,
  Package,
  Wallet,
  TrendingUp,
  Building2,
  Clock,
  CheckCircle,
  XCircle,
  Utensils
} from 'lucide-react'

const statusConfig: Record<string, { 
  label: string
  variant: 'default' | 'secondary' | 'success' | 'warning' | 'destructive'
}> = {
  pending: { label: '確認待ち', variant: 'warning' },
  confirmed: { label: '確認済み', variant: 'default' },
  preparing: { label: '調理中', variant: 'secondary' },
  delivered: { label: '配達完了', variant: 'success' },
  cancelled: { label: 'キャンセル', variant: 'destructive' },
}

export default function AdminPage() {
  const { user } = useAuthStore()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState<string>('')

  const { data: dashboard } = useQuery({
    queryKey: ['admin', 'dashboard'],
    queryFn: () => adminApi.getDashboard(),
  })

  const { data: orders } = useQuery({
    queryKey: ['admin', 'orders', { status: statusFilter }],
    queryFn: () => adminApi.getOrders({ 
      status: statusFilter || undefined 
    }),
  })

  const { data: employees } = useQuery({
    queryKey: ['admin', 'employees'],
    queryFn: () => adminApi.getEmployees(),
  })

  const updateStatus = useMutation({
    mutationFn: ({ orderId, status }: { orderId: string; status: string }) =>
      adminApi.updateOrderStatus(orderId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'orders'] })
      queryClient.invalidateQueries({ queryKey: ['admin', 'dashboard'] })
      toast({ title: 'ステータスを更新しました' })
    },
  })

  // 管理者権限チェック
  if (user?.role === 'employee') {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">このページにアクセスする権限がありません</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">管理画面</h1>
        <p className="text-muted-foreground">
          {user?.role === 'admin' ? '管理者' : '経理担当'}としてログイン中
        </p>
      </div>

      {/* ダッシュボード統計 */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">今月の注文数</CardTitle>
            <Package className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">
              {dashboard?.total_orders_this_month || 0}
            </div>
            <p className="text-xs text-muted-foreground">件の注文</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">補助金使用額</CardTitle>
            <Wallet className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-primary">
              {formatPrice(dashboard?.total_subsidy_used || 0)}
            </div>
            <p className="text-xs text-muted-foreground">今月の合計</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">自己負担額</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">
              {formatPrice(dashboard?.total_self_payment || 0)}
            </div>
            <p className="text-xs text-muted-foreground">今月の合計</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">従業員数</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">
              {employees?.length || 0}
            </div>
            <p className="text-xs text-muted-foreground">アクティブ</p>
          </CardContent>
        </Card>
      </div>

      {/* 人気メニュー & 部署別集計 */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5" />
              人気メニュー
            </CardTitle>
          </CardHeader>
          <CardContent>
            {dashboard?.popular_menus && dashboard.popular_menus.length > 0 ? (
              <div className="space-y-4">
                {dashboard.popular_menus.map((menu, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <span className="text-lg font-bold text-muted-foreground w-6">
                        {index + 1}
                      </span>
                      <span>{menu.name}</span>
                    </div>
                    <Badge variant="secondary">{menu.count} 件</Badge>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-muted-foreground text-center py-4">
                データがありません
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building2 className="h-5 w-5" />
              部署別注文数
            </CardTitle>
          </CardHeader>
          <CardContent>
            {dashboard?.order_by_department && dashboard.order_by_department.length > 0 ? (
              <div className="space-y-4">
                {dashboard.order_by_department.map((dept, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <span>{dept.name}</span>
                    <Badge variant="outline">{dept.count} 件</Badge>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-muted-foreground text-center py-4">
                データがありません
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* 注文管理 */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>注文管理</CardTitle>
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="ステータス" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">すべて</SelectItem>
              <SelectItem value="pending">確認待ち</SelectItem>
              <SelectItem value="confirmed">確認済み</SelectItem>
              <SelectItem value="preparing">調理中</SelectItem>
              <SelectItem value="delivered">配達完了</SelectItem>
              <SelectItem value="cancelled">キャンセル</SelectItem>
            </SelectContent>
          </Select>
        </CardHeader>
        <CardContent>
          {orders && orders.length > 0 ? (
            <div className="space-y-4">
              {orders.slice(0, 10).map((order) => (
                <div key={order.id} className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-muted rounded-lg flex items-center justify-center">
                      <Utensils className="h-6 w-6 text-muted-foreground" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm">{order.order_number}</span>
                        <Badge variant={statusConfig[order.status].variant}>
                          {statusConfig[order.status].label}
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground">
                        {order.vendor?.name} • {formatDate(order.delivery_date)}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <p className="font-medium">{formatPrice(order.total_amount)}</p>
                      <p className="text-xs text-muted-foreground">
                        補助: {formatPrice(order.company_subsidy || 0)}
                      </p>
                    </div>
                    <Select 
                      value={order.status}
                      onValueChange={(status) => updateStatus.mutate({ 
                        orderId: order.id, 
                        status 
                      })}
                    >
                      <SelectTrigger className="w-[140px]">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="pending">確認待ち</SelectItem>
                        <SelectItem value="confirmed">確認済み</SelectItem>
                        <SelectItem value="preparing">調理中</SelectItem>
                        <SelectItem value="delivered">配達完了</SelectItem>
                        <SelectItem value="cancelled">キャンセル</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-muted-foreground text-center py-8">
              注文がありません
            </p>
          )}
        </CardContent>
      </Card>

      {/* 従業員一覧 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-5 w-5" />
            従業員一覧
          </CardTitle>
        </CardHeader>
        <CardContent>
          {employees && employees.length > 0 ? (
            <div className="space-y-2">
              {employees.map((employee) => (
                <div key={employee.id} className="flex items-center justify-between p-3 border rounded-lg">
                  <div>
                    <p className="font-medium">{employee.full_name}</p>
                    <p className="text-sm text-muted-foreground">{employee.email}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge variant="outline">{employee.role}</Badge>
                    <div className="text-right">
                      <p className="text-sm font-medium">
                        {employee.subsidy_remaining !== undefined ? `残高: ${formatPrice(employee.subsidy_remaining)}` : ''}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {employee.subsidy_used !== undefined ? `使用: ${formatPrice(employee.subsidy_used)}` : ''}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-muted-foreground text-center py-8">
              従業員がいません
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

