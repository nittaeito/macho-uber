'use client'

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import { orderApi } from '@/lib/api'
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
import { formatPrice, formatDate } from '@/lib/utils'
import { 
  ChevronRight,
  Utensils,
  Package,
  Clock,
  CheckCircle,
  XCircle
} from 'lucide-react'

const statusConfig: Record<string, { 
  label: string
  variant: 'default' | 'secondary' | 'success' | 'warning' | 'destructive'
  icon: React.ElementType
}> = {
  pending: { label: '確認待ち', variant: 'warning', icon: Clock },
  confirmed: { label: '確認済み', variant: 'default', icon: CheckCircle },
  preparing: { label: '調理中', variant: 'secondary', icon: Utensils },
  delivered: { label: '配達完了', variant: 'success', icon: Package },
  cancelled: { label: 'キャンセル', variant: 'destructive', icon: XCircle },
}

export default function OrdersPage() {
  const [statusFilter, setStatusFilter] = useState<string>('')

  const { data: orders, isLoading } = useQuery({
    queryKey: ['orders', { status: statusFilter }],
    queryFn: () => orderApi.getMyOrders({ 
      status: statusFilter || undefined 
    }),
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">注文履歴</h1>
          <p className="text-muted-foreground">過去の注文を確認できます</p>
        </div>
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
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
        </div>
      ) : orders && orders.length > 0 ? (
        <div className="space-y-4">
          {orders.map((order) => {
            const status = statusConfig[order.status]
            const StatusIcon = status.icon
            
            return (
              <Link key={order.id} href={`/orders/${order.id}`}>
                <Card className="hover:shadow-md transition-shadow">
                  <CardContent className="p-6">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className="w-16 h-16 bg-muted rounded-lg flex items-center justify-center">
                          <StatusIcon className="h-8 w-8 text-muted-foreground" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2 mb-1">
                            <span className="font-mono text-sm text-muted-foreground">
                              {order.order_number}
                            </span>
                            <Badge variant={status.variant}>
                              {status.label}
                            </Badge>
                          </div>
                          <h3 className="font-semibold">{order.vendor?.name || '店舗不明'}</h3>
                          <p className="text-sm text-muted-foreground">
                            {formatDate(order.delivery_date)} {order.delivery_time_slot?.slice(0, 5) || order.delivery_date}
                          </p>
                        </div>
                      </div>
                      <div className="text-right flex items-center gap-4">
                        <div>
                          <p className="text-lg font-bold">{formatPrice(order.total_amount || 0)}</p>
                          <p className="text-sm text-muted-foreground">
                            補助: {formatPrice(order.company_subsidy || 0)} / 自己負担: {formatPrice(order.user_payment || 0)}
                          </p>
                        </div>
                        <ChevronRight className="h-5 w-5 text-muted-foreground" />
                      </div>
                    </div>
                    
                    {/* 注文商品プレビュー */}
                    <div className="mt-4 pt-4 border-t">
                      <div className="flex flex-wrap gap-2">
                        {order.items.slice(0, 3).map((item) => (
                          <Badge key={item.id} variant="outline">
                            {item.bento_menu?.name || 'メニュー'} × {item.quantity}
                          </Badge>
                        ))}
                        {order.items.length > 3 && (
                          <Badge variant="outline">
                            他 {order.items.length - 3} 件
                          </Badge>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            )
          })}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center">
              <Package className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
              <p className="text-muted-foreground mb-4">注文履歴がありません</p>
              <Link href="/menus">
                <Button>弁当を注文する</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

