'use client'

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { orderApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice, formatDate } from '@/lib/utils'
import { 
  ArrowLeft,
  Utensils,
  MapPin,
  Clock,
  CreditCard,
  Package,
  CheckCircle,
  XCircle,
  RefreshCw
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

export default function OrderDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter()
  const { toast } = useToast()
  const queryClient = useQueryClient()

  const { data: order, isLoading } = useQuery({
    queryKey: ['order', params.id],
    queryFn: () => orderApi.getOrder(params.id),
  })

  const cancelOrder = useMutation({
    mutationFn: () => orderApi.cancel(params.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['order', params.id] })
      queryClient.invalidateQueries({ queryKey: ['orders'] })
      toast({
        title: '注文をキャンセルしました',
      })
    },
    onError: (error: Error) => {
      toast({
        variant: 'destructive',
        title: 'キャンセルに失敗しました',
        description: error.message,
      })
    },
  })

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    )
  }

  if (!order) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">注文が見つかりませんでした</p>
        <Button onClick={() => router.push('/orders')} className="mt-4">
          注文一覧に戻る
        </Button>
      </div>
    )
  }

  const status = statusConfig[order.status]
  const StatusIcon = status.icon
  const canCancel = ['pending', 'confirmed'].includes(order.status)

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <Button variant="ghost" onClick={() => router.back()}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        戻る
      </Button>

      {/* 注文ヘッダー */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono">
                {order.order_number}
              </p>
              <CardTitle className="mt-1">{order.vendor?.name}</CardTitle>
            </div>
            <Badge variant={status.variant} className="h-8 text-sm">
              <StatusIcon className="mr-1 h-4 w-4" />
              {status.label}
            </Badge>
          </div>
        </CardHeader>
      </Card>

      {/* 配達情報 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <MapPin className="h-5 w-5" />
            配達情報
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-center gap-3">
            <Clock className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="font-medium">
                {formatDate(order.delivery_date)} {order.delivery_time_slot?.slice(0, 5) || ''}
              </p>
              <p className="text-sm text-muted-foreground">配達予定日時</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <MapPin className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="font-medium">{order.delivery_address}</p>
              <p className="text-sm text-muted-foreground">配達先住所</p>
            </div>
          </div>
          {order.notes && (
            <div className="bg-muted p-3 rounded-lg">
              <p className="text-sm">{order.notes}</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* 注文内容 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Utensils className="h-5 w-5" />
            注文内容
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {order.items.map((item) => (
              <div key={item.id} className="flex items-center justify-between py-3 border-b last:border-0">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-muted rounded-lg flex items-center justify-center">
                    <Utensils className="h-5 w-5 text-muted-foreground" />
                  </div>
                  <div>
                    <p className="font-medium">{item.bento_menu?.name || 'メニュー'}</p>
                    <p className="text-sm text-muted-foreground">
                      {formatPrice(item.unit_price)} × {item.quantity}
                    </p>
                  </div>
                </div>
                <p className="font-medium">{formatPrice(item.subtotal)}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* 支払い情報 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <CreditCard className="h-5 w-5" />
            支払い情報
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex justify-between">
            <span>小計</span>
            <span>{formatPrice(order.total_amount)}</span>
          </div>
          <div className="flex justify-between text-green-600">
            <span>補助金適用</span>
            <span>-{formatPrice(order.subsidy_used)}</span>
          </div>
          <div className="flex justify-between font-bold text-lg border-t pt-3">
            <span>お支払い金額</span>
            <span className="text-primary">{formatPrice(order.self_payment)}</span>
          </div>
        </CardContent>
        <CardFooter className="flex gap-2">
          {canCancel && (
            <Button 
              variant="destructive" 
              onClick={() => cancelOrder.mutate()}
              disabled={cancelOrder.isPending}
            >
              <XCircle className="mr-2 h-4 w-4" />
              注文をキャンセル
            </Button>
          )}
          {order.status === 'delivered' && (
            <Button variant="outline" onClick={() => router.push(`/menus`)}>
              <RefreshCw className="mr-2 h-4 w-4" />
              再注文する
            </Button>
          )}
        </CardFooter>
      </Card>

      {/* タイムライン */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">注文状況</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {['pending', 'confirmed', 'preparing', 'delivered'].map((step, index) => {
              const stepConfig = statusConfig[step]
              const StepIcon = stepConfig.icon
              const isActive = ['pending', 'confirmed', 'preparing', 'delivered'].indexOf(order.status) >= index
              const isCurrent = order.status === step
              
              return (
                <div key={step} className="flex items-center gap-4">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                    isActive ? 'bg-primary text-white' : 'bg-muted text-muted-foreground'
                  } ${isCurrent ? 'ring-4 ring-primary/20' : ''}`}>
                    <StepIcon className="h-5 w-5" />
                  </div>
                  <div>
                    <p className={`font-medium ${isActive ? '' : 'text-muted-foreground'}`}>
                      {stepConfig.label}
                    </p>
                  </div>
                </div>
              )
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

