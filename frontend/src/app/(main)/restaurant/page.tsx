'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/auth-store'
import { restaurantApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice, formatDate } from '@/lib/utils'
import { 
  Package, 
  DollarSign, 
  Star, 
  AlertCircle,
  Clock,
  CheckCircle,
  XCircle,
  Utensils
} from 'lucide-react'
import Link from 'next/link'

export default function RestaurantDashboardPage() {
  const { user } = useAuthStore()
  const { toast } = useToast()
  const queryClient = useQueryClient()

  const { data: dashboard, isLoading } = useQuery({
    queryKey: ['restaurant', 'dashboard'],
    queryFn: () => restaurantApi.getDashboard(),
  })

  const updateStatusMutation = useMutation({
    mutationFn: (status: string) => restaurantApi.updateOperatingStatus(status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'dashboard'] })
      toast({ title: '営業ステータスを更新しました' })
    },
  })

  const handleStatusChange = (status: string) => {
    updateStatusMutation.mutate(status)
  }

  if (user?.user_type !== 'restaurant_owner') {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">このページにアクセスする権限がありません</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">レストラン管理画面</h1>
          <p className="text-muted-foreground">出店者ダッシュボード</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={dashboard?.operating_status === 'open' ? 'default' : 'secondary'}>
            {dashboard?.operating_status === 'open' ? '営業中' : 
             dashboard?.operating_status === 'preparing' ? '準備中' : '休業中'}
          </Badge>
          <Button
            onClick={() => handleStatusChange(
              dashboard?.operating_status === 'open' ? 'closed' : 'open'
            )}
            variant="outline"
            size="sm"
          >
            {dashboard?.operating_status === 'open' ? '休業にする' : '営業を開始'}
          </Button>
        </div>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
        </div>
      ) : (
        <>
          {/* 今日の実績 */}
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">注文数</CardTitle>
                <Package className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">{dashboard?.today_orders || 0}</div>
                <p className="text-xs text-muted-foreground">今日の注文</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">売上</CardTitle>
                <DollarSign className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-primary">
                  {formatPrice(dashboard?.today_sales || 0)}
                </div>
                <p className="text-xs text-muted-foreground">今日の売上</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">平均評価</CardTitle>
                <Star className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">
                  {dashboard?.average_rating ? `★${dashboard.average_rating.toFixed(1)}` : '-'}
                </div>
                <p className="text-xs text-muted-foreground">評価</p>
              </CardContent>
            </Card>
          </div>

          {/* 新規注文 */}
          {dashboard?.new_orders && dashboard.new_orders.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertCircle className="h-5 w-5 text-orange-500" />
                  新規注文 ({dashboard.new_orders.length}件)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboard.new_orders.map((order: any) => (
                    <Link key={order.id} href={`/restaurant/orders/${order.id}`}>
                      <Card className="hover:shadow-md transition-shadow">
                        <CardContent className="p-4">
                          <div className="flex items-center justify-between">
                            <div>
                              <div className="flex items-center gap-2 mb-2">
                                <span className="font-mono text-sm">{order.order_number}</span>
                                <Badge variant="default">新規</Badge>
                              </div>
                              <p className="text-sm text-muted-foreground">
                                {formatDate(order.delivery_date)} {order.delivery_time_slot}
                              </p>
                              <p className="font-semibold mt-1">{formatPrice(order.total_amount)}</p>
                            </div>
                            <div className="flex gap-2">
                              <Button 
                                variant="outline" 
                                size="sm"
                                onClick={(e) => {
                                  e.preventDefault()
                                  // 受諾処理
                                }}
                              >
                                受諾
                              </Button>
                              <Button 
                                variant="destructive" 
                                size="sm"
                                onClick={(e) => {
                                  e.preventDefault()
                                  // 拒否処理
                                }}
                              >
                                拒否
                              </Button>
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    </Link>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* 進行中の注文 */}
          {dashboard?.active_orders && dashboard.active_orders.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>進行中の注文</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboard.active_orders.map((order: any) => (
                    <Link key={order.id} href={`/restaurant/orders/${order.id}`}>
                      <Card className="hover:shadow-md transition-shadow">
                        <CardContent className="p-4">
                          <div className="flex items-center justify-between">
                            <div>
                              <div className="flex items-center gap-2 mb-2">
                                <span className="font-mono text-sm">{order.order_number}</span>
                                <Badge variant={order.status === 'preparing' ? 'secondary' : 'default'}>
                                  {order.status === 'preparing' ? '調理中' : '確認済み'}
                                </Badge>
                              </div>
                              <p className="font-semibold">{formatPrice(order.total_amount)}</p>
                              <p className="text-sm text-muted-foreground">
                                {formatDate(order.delivery_date)} {order.delivery_time_slot}
                              </p>
                            </div>
                            <Button variant="outline">
                              詳細
                            </Button>
                          </div>
                        </CardContent>
                      </Card>
                    </Link>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* メニュー */}
          <div className="grid gap-4 md:grid-cols-3">
            <Link href="/restaurant/menu">
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Utensils className="h-5 w-5" />
                    メニュー管理
                  </CardTitle>
                </CardHeader>
              </Card>
            </Link>

            <Link href="/restaurant/orders">
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Package className="h-5 w-5" />
                    注文履歴
                  </CardTitle>
                </CardHeader>
              </Card>
            </Link>

            <Link href="/restaurant/sales">
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <DollarSign className="h-5 w-5" />
                    売上統計
                  </CardTitle>
                </CardHeader>
              </Card>
            </Link>
          </div>
        </>
      )}
    </div>
  )
}

