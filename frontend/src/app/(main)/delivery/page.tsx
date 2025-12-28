'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/auth-store'
import { deliveryApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { 
  Package, 
  DollarSign, 
  Star, 
  MapPin, 
  Clock,
  CheckCircle,
  XCircle,
  Navigation
} from 'lucide-react'
import Link from 'next/link'

export default function DeliveryDashboardPage() {
  const { user } = useAuthStore()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const [isOnline, setIsOnline] = useState(false)

  const { data: dashboard, isLoading } = useQuery({
    queryKey: ['delivery', 'dashboard'],
    queryFn: () => deliveryApi.getDashboard(),
  })

  const updateStatusMutation = useMutation({
    mutationFn: (isAvailable: boolean) => 
      deliveryApi.updateStaffStatus(user?.id || '', isAvailable),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery', 'dashboard'] })
      toast({ title: 'ステータスを更新しました' })
    },
  })

  const handleToggleStatus = () => {
    const newStatus = !isOnline
    setIsOnline(newStatus)
    updateStatusMutation.mutate(newStatus)
  }

  if (user?.user_type !== 'macho_staff') {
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
          <h1 className="text-2xl font-bold">配達ダッシュボード</h1>
          <p className="text-muted-foreground">MACHO配達アプリ</p>
        </div>
        <Button
          onClick={handleToggleStatus}
          variant={isOnline ? "default" : "outline"}
          className="flex items-center gap-2"
        >
          <div className={`w-2 h-2 rounded-full ${isOnline ? 'bg-green-500' : 'bg-gray-400'}`} />
          {isOnline ? 'オンライン' : 'オフライン'}
        </Button>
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
                <CardTitle className="text-sm font-medium">完了</CardTitle>
                <Package className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">{dashboard?.today_completed || 0}</div>
                <p className="text-xs text-muted-foreground">件の配達</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">売上</CardTitle>
                <DollarSign className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-primary">
                  {formatPrice(dashboard?.today_earnings || 0)}
                </div>
                <p className="text-xs text-muted-foreground">今日の合計</p>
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

          {/* 新規リクエスト */}
          {dashboard?.new_requests && dashboard.new_requests.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Package className="h-5 w-5" />
                  新規配達リクエスト ({dashboard.new_requests.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboard.new_requests.map((request: any) => (
                    <Link key={request.order_id} href={`/delivery/requests/${request.order_id}`}>
                      <Card className="hover:shadow-md transition-shadow">
                        <CardContent className="p-4">
                          <div className="flex items-center justify-between">
                            <div>
                              <div className="flex items-center gap-2 mb-2">
                                <span className="font-mono text-sm">{request.order_number}</span>
                                <Badge variant="default">新規</Badge>
                              </div>
                              <p className="font-semibold">{request.vendor_name}</p>
                              <p className="text-sm text-muted-foreground">{request.delivery_address}</p>
                              <p className="text-sm text-muted-foreground mt-1">
                                配達料: {formatPrice(request.delivery_fee || 0)}
                              </p>
                            </div>
                            <Button>受諾</Button>
                          </div>
                        </CardContent>
                      </Card>
                    </Link>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* 進行中の配達 */}
          {dashboard?.active_deliveries && dashboard.active_deliveries.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>進行中の配達</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboard.active_deliveries.map((delivery: any) => (
                    <Link key={delivery.id} href={`/delivery/orders/${delivery.id}`}>
                      <Card className="hover:shadow-md transition-shadow">
                        <CardContent className="p-4">
                          <div className="flex items-center justify-between">
                            <div>
                              <div className="flex items-center gap-2 mb-2">
                                <span className="font-mono text-sm">#{delivery.order?.order_number || delivery.order_id}</span>
                                <Badge variant="secondary">{delivery.status}</Badge>
                              </div>
                              <p className="font-semibold">{delivery.order?.vendor?.name || '店舗不明'}</p>
                              <p className="text-sm text-muted-foreground">{delivery.order?.delivery_address}</p>
                            </div>
                            <Button variant="outline">
                              <Navigation className="mr-2 h-4 w-4" />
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
          <div className="grid gap-4 md:grid-cols-2">
            <Link href="/delivery/history">
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="h-5 w-5" />
                    配達履歴
                  </CardTitle>
                </CardHeader>
              </Card>
            </Link>

            <Link href="/delivery/earnings">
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

