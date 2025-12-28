'use client'

import { useState } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { deliveryApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { MapPin, Package, Navigation, CheckCircle, Camera, ArrowLeft } from 'lucide-react'
import Link from 'next/link'

export default function DeliveryOrderDetailPage() {
  const router = useRouter()
  const params = useParams()
  const deliveryOrderId = params.id as string
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const [deliveryMethod, setDeliveryMethod] = useState<'hand_to_hand' | 'contactless'>('hand_to_hand')

  const { data: deliveryOrder, isLoading } = useQuery({
    queryKey: ['delivery', 'order', deliveryOrderId],
    queryFn: () => deliveryApi.getDeliveryOrder(deliveryOrderId),
  })

  const updateStatusMutation = useMutation({
    mutationFn: (status: string) => deliveryApi.updateStatus(deliveryOrderId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery', 'order', deliveryOrderId] })
      queryClient.invalidateQueries({ queryKey: ['delivery', 'dashboard'] })
      toast({ title: 'ステータスを更新しました' })
    },
  })

  const completePickupMutation = useMutation({
    mutationFn: () => deliveryApi.completePickup(deliveryOrderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery', 'order', deliveryOrderId] })
      toast({ title: '商品受取を完了しました' })
    },
  })

  const completeDeliveryMutation = useMutation({
    mutationFn: (data: { delivery_method: string; photo_url?: string; notes?: string }) =>
      deliveryApi.completeDelivery(deliveryOrderId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery', 'order', deliveryOrderId] })
      queryClient.invalidateQueries({ queryKey: ['delivery', 'dashboard'] })
      toast({ title: '配達を完了しました' })
      router.push('/delivery')
    },
  })

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    )
  }

  if (!deliveryOrder) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">配達注文が見つかりません</p>
        <Link href="/delivery">
          <Button className="mt-4">ダッシュボードに戻る</Button>
        </Link>
      </div>
    )
  }

  const order = deliveryOrder.order

  const getStatusActions = () => {
    switch (deliveryOrder.status) {
      case 'accepted':
      case 'picking_up':
        return (
          <Button onClick={() => updateStatusMutation.mutate('at_restaurant')}>
            店舗到着
          </Button>
        )
      case 'at_restaurant':
        return (
          <Button onClick={() => completePickupMutation.mutate()}>
            商品受取完了
          </Button>
        )
      case 'picked_up':
      case 'delivering':
        return (
          <Button onClick={() => updateStatusMutation.mutate('at_destination')}>
            配達先到着
          </Button>
        )
      case 'at_destination':
        return (
          <Card>
            <CardHeader>
              <CardTitle>配達完了</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium">受取方法</label>
                <div className="flex gap-4 mt-2">
                  <Button
                    variant={deliveryMethod === 'hand_to_hand' ? 'default' : 'outline'}
                    onClick={() => setDeliveryMethod('hand_to_hand')}
                  >
                    対面受渡
                  </Button>
                  <Button
                    variant={deliveryMethod === 'contactless' ? 'default' : 'outline'}
                    onClick={() => setDeliveryMethod('contactless')}
                  >
                    置き配
                  </Button>
                </div>
              </div>
              <Button
                onClick={() => completeDeliveryMutation.mutate({ delivery_method: deliveryMethod })}
                disabled={completeDeliveryMutation.isPending}
                className="w-full"
              >
                <CheckCircle className="mr-2 h-4 w-4" />
                配達完了
              </Button>
            </CardContent>
          </Card>
        )
      default:
        return null
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <Button variant="ghost" onClick={() => router.back()}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        戻る
      </Button>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>配達 #{deliveryOrder.order?.order_number || deliveryOrder.order_id}</CardTitle>
            <Badge variant="secondary">{deliveryOrder.status}</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* 店舗情報 */}
          <div>
            <h3 className="font-semibold mb-3 flex items-center gap-2">
              <Package className="h-5 w-5" />
              店舗情報
            </h3>
            <div className="space-y-2">
              <p className="font-medium">{order?.vendor?.name || '店舗不明'}</p>
              {order?.vendor?.address && (
                <p className="text-sm text-muted-foreground flex items-center gap-2">
                  <MapPin className="h-4 w-4" />
                  {order.vendor.address}
                </p>
              )}
            </div>
            <Button variant="outline" className="mt-3">
              <Navigation className="mr-2 h-4 w-4" />
              ナビ開始
            </Button>
          </div>

          {/* 配達先情報 */}
          <div>
            <h3 className="font-semibold mb-3 flex items-center gap-2">
              <MapPin className="h-5 w-5" />
              配達先
            </h3>
            <p className="text-sm text-muted-foreground">{order?.delivery_address}</p>
            <Button variant="outline" className="mt-3">
              <Navigation className="mr-2 h-4 w-4" />
              ナビ開始
            </Button>
          </div>

          {/* 注文内容 */}
          {order?.items && order.items.length > 0 && (
            <div>
              <h3 className="font-semibold mb-3">注文内容</h3>
              <div className="space-y-2">
                {order.items.map((item: any) => (
                  <div key={item.id} className="flex justify-between text-sm">
                    <span>{item.bento_menu?.name || 'メニュー'} × {item.quantity}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 配達料 */}
          <div className="border-t pt-4">
            <div className="flex justify-between items-center">
              <span className="font-semibold">配達料</span>
              <span className="text-lg font-bold">{formatPrice(deliveryOrder.delivery_fee || 0)}</span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* アクション */}
      {getStatusActions()}
    </div>
  )
}

