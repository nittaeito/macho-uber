'use client'

import { useState } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { deliveryApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { MapPin, Package, DollarSign, Clock, ArrowLeft, CheckCircle, XCircle } from 'lucide-react'
import Link from 'next/link'

export default function DeliveryRequestPage() {
  const router = useRouter()
  const params = useParams()
  const orderId = params.orderId as string
  const { toast } = useToast()
  const queryClient = useQueryClient()

  const { data: requests, isLoading } = useQuery({
    queryKey: ['delivery', 'requests'],
    queryFn: () => deliveryApi.getRequests(),
  })

  const request = requests?.find(r => r.order_id === orderId)

  const acceptMutation = useMutation({
    mutationFn: () => deliveryApi.acceptRequest(orderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery', 'requests'] })
      queryClient.invalidateQueries({ queryKey: ['delivery', 'dashboard'] })
      toast({ title: '配達リクエストを受諾しました' })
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

  if (!request) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">配達リクエストが見つかりません</p>
        <Link href="/delivery">
          <Button className="mt-4">ダッシュボードに戻る</Button>
        </Link>
      </div>
    )
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <Button variant="ghost" onClick={() => router.back()}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        戻る
      </Button>

      <Card>
        <CardHeader>
          <CardTitle>配達リクエスト #{request.order_number}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* 店舗情報 */}
          <div>
            <h3 className="font-semibold mb-3 flex items-center gap-2">
              <Package className="h-5 w-5" />
              店舗情報
            </h3>
            <div className="space-y-2">
              <p className="font-medium">{request.vendor_name}</p>
              {request.vendor_address && (
                <p className="text-sm text-muted-foreground flex items-center gap-2">
                  <MapPin className="h-4 w-4" />
                  {request.vendor_address}
                </p>
              )}
            </div>
          </div>

          {/* 配達先情報 */}
          <div>
            <h3 className="font-semibold mb-3 flex items-center gap-2">
              <MapPin className="h-5 w-5" />
              配達先
            </h3>
            <p className="text-sm text-muted-foreground">{request.delivery_address}</p>
          </div>

          {/* 配達希望時間 */}
          <div>
            <h3 className="font-semibold mb-3 flex items-center gap-2">
              <Clock className="h-5 w-5" />
              配達希望時間
            </h3>
            <p className="text-sm">{request.delivery_time_slot || '指定なし'}</p>
          </div>

          {/* 注文内容 */}
          {request.items && request.items.length > 0 && (
            <div>
              <h3 className="font-semibold mb-3">注文内容</h3>
              <div className="space-y-2">
                {request.items.map((item: any, index: number) => (
                  <div key={index} className="flex justify-between text-sm">
                    <span>{item.name} × {item.quantity}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 配達料 */}
          <div className="border-t pt-4">
            <div className="flex justify-between items-center">
              <span className="font-semibold flex items-center gap-2">
                <DollarSign className="h-5 w-5" />
                配達料
              </span>
              <span className="text-lg font-bold">{formatPrice(request.delivery_fee || 0)}</span>
            </div>
          </div>
        </CardContent>
        <CardFooter className="flex gap-4">
          <Button
            variant="outline"
            onClick={() => router.back()}
            className="flex-1"
          >
            <XCircle className="mr-2 h-4 w-4" />
            拒否
          </Button>
          <Button
            onClick={() => acceptMutation.mutate()}
            disabled={acceptMutation.isPending}
            className="flex-1"
          >
            <CheckCircle className="mr-2 h-4 w-4" />
            {acceptMutation.isPending ? '処理中...' : '受諾'}
          </Button>
        </CardFooter>
      </Card>
    </div>
  )
}

