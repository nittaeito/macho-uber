'use client'

import { useState } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { restaurantApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice, formatDate } from '@/lib/utils'
import { MapPin, Package, Clock, ArrowLeft, CheckCircle, XCircle, Utensils } from 'lucide-react'
import Link from 'next/link'

export default function RestaurantOrderDetailPage() {
  const router = useRouter()
  const params = useParams()
  const orderId = params.id as string
  const { toast } = useToast()
  const queryClient = useQueryClient()

  const { data: order, isLoading } = useQuery({
    queryKey: ['restaurant', 'order', orderId],
    queryFn: () => restaurantApi.getOrder(orderId),
  })

  const acceptMutation = useMutation({
    mutationFn: () => restaurantApi.acceptOrder(orderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'order', orderId] })
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'dashboard'] })
      toast({ title: '注文を受諾しました' })
    },
  })

  const rejectMutation = useMutation({
    mutationFn: () => restaurantApi.rejectOrder(orderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'order', orderId] })
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'dashboard'] })
      toast({ title: '注文を拒否しました' })
      router.push('/restaurant')
    },
  })

  const cookingCompleteMutation = useMutation({
    mutationFn: () => restaurantApi.cookingComplete(orderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'order', orderId] })
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'dashboard'] })
      toast({ title: '調理完了とマークしました' })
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
        <p className="text-muted-foreground">注文が見つかりません</p>
        <Link href="/restaurant">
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
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono">{order.order_number}</p>
              <CardTitle className="mt-1">注文詳細</CardTitle>
            </div>
            <Badge variant={
              order.status === 'delivered' ? 'default' :
              order.status === 'cancelled' ? 'destructive' :
              order.status === 'preparing' ? 'secondary' : 'warning'
            }>
              {order.status === 'delivered' ? '配達完了' :
               order.status === 'cancelled' ? 'キャンセル' :
               order.status === 'preparing' ? '調理中' :
               order.status === 'confirmed' ? '確認済み' : '確認待ち'}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* 配達情報 */}
          <div>
            <h3 className="font-semibold mb-3 flex items-center gap-2">
              <Clock className="h-5 w-5" />
              配達情報
            </h3>
            <div className="space-y-2">
              <p className="font-medium">
                {formatDate(order.delivery_date)} {order.delivery_time_slot}
              </p>
              <p className="text-sm text-muted-foreground flex items-center gap-2">
                <MapPin className="h-4 w-4" />
                {order.delivery_address}
              </p>
            </div>
          </div>

          {/* 注文内容 */}
          {order.items && order.items.length > 0 && (
            <div>
              <h3 className="font-semibold mb-3 flex items-center gap-2">
                <Utensils className="h-5 w-5" />
                注文内容
              </h3>
              <div className="space-y-3">
                {order.items.map((item: any) => (
                  <div key={item.id} className="flex justify-between items-center p-3 border rounded-lg">
                    <div>
                      <p className="font-medium">{item.bento_menu?.name || 'メニュー'}</p>
                      <p className="text-sm text-muted-foreground">数量: {item.quantity}</p>
                    </div>
                    <p className="font-semibold">{formatPrice(item.subtotal || 0)}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 合計 */}
          <div className="border-t pt-4 space-y-2">
            <div className="flex justify-between text-sm">
              <span>小計</span>
              <span>{formatPrice(order.subtotal || 0)}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>配送料</span>
              <span>{formatPrice(order.delivery_fee || 0)}</span>
            </div>
            <div className="flex justify-between text-lg font-bold pt-2 border-t">
              <span>合計</span>
              <span>{formatPrice(order.total_amount || 0)}</span>
            </div>
          </div>

          {/* メモ */}
          {order.notes && (
            <div className="bg-muted p-3 rounded-lg">
              <p className="text-sm font-medium mb-1">お客様からの要望</p>
              <p className="text-sm">{order.notes}</p>
            </div>
          )}
        </CardContent>
        <CardFooter className="flex gap-4">
          {order.status === 'pending' && (
            <>
              <Button
                variant="outline"
                onClick={() => rejectMutation.mutate()}
                disabled={rejectMutation.isPending}
                className="flex-1"
              >
                <XCircle className="mr-2 h-4 w-4" />
                拒否する
              </Button>
              <Button
                onClick={() => acceptMutation.mutate()}
                disabled={acceptMutation.isPending}
                className="flex-1"
              >
                <CheckCircle className="mr-2 h-4 w-4" />
                {acceptMutation.isPending ? '処理中...' : '注文を受ける'}
              </Button>
            </>
          )}
          {order.status === 'confirmed' && (
            <Button
              onClick={() => cookingCompleteMutation.mutate()}
              disabled={cookingCompleteMutation.isPending}
              className="w-full"
            >
              <Utensils className="mr-2 h-4 w-4" />
              {cookingCompleteMutation.isPending ? '処理中...' : '調理完了'}
            </Button>
          )}
        </CardFooter>
      </Card>
    </div>
  )
}

