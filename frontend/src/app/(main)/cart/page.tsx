'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useQuery, useMutation } from '@tanstack/react-query'
import { useCartStore } from '@/stores/cart-store'
import { useAuthStore } from '@/stores/auth-store'
import { orderApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { 
  Minus, 
  Plus, 
  Trash2, 
  ShoppingCart,
  Utensils,
  MapPin,
  Clock
} from 'lucide-react'

export default function CartPage() {
  const router = useRouter()
  const { toast } = useToast()
  const { user } = useAuthStore()
  const { 
    items, 
    removeItem, 
    updateQuantity, 
    clearCart, 
    getTotalAmount,
    deliveryDate,
    deliveryTime,
    deliveryAddress,
    notes,
    setDeliveryInfo,
    vendorId
  } = useCartStore()

  const totalAmount = getTotalAmount()

  const { data: calculation } = useQuery({
    queryKey: ['subsidy-calculation', totalAmount],
    queryFn: () => orderApi.calculatePayment(totalAmount),
    enabled: totalAmount > 0,
  })

  const createOrder = useMutation({
    mutationFn: () => {
      if (!vendorId || !deliveryDate || !deliveryTime || !deliveryAddress) {
        throw new Error('必要な情報が入力されていません')
      }
      return orderApi.create({
        vendor_id: vendorId,
        delivery_date: deliveryDate,
        delivery_time: deliveryTime,
        delivery_address: deliveryAddress,
        notes: notes || undefined,
        items: items.map(item => ({
          bento_menu_id: item.menu.id,
          quantity: item.quantity,
        })),
      })
    },
    onSuccess: (order) => {
      clearCart()
      toast({
        title: '注文が完了しました',
        description: `注文番号: ${order.order_number}`,
      })
      router.push(`/orders/${order.id}`)
    },
    onError: (error: Error) => {
      toast({
        variant: 'destructive',
        title: '注文に失敗しました',
        description: error.message,
      })
    },
  })

  const handleOrder = () => {
    if (!deliveryDate || !deliveryTime || !deliveryAddress) {
      toast({
        variant: 'destructive',
        title: '入力エラー',
        description: '配達日時と配達先を入力してください',
      })
      return
    }
    createOrder.mutate()
  }

  // 明日以降の日付を取得
  const tomorrow = new Date()
  tomorrow.setDate(tomorrow.getDate() + 1)
  const minDate = tomorrow.toISOString().split('T')[0]

  if (items.length === 0) {
    return (
      <div className="max-w-2xl mx-auto">
        <Card>
          <CardContent className="pt-6">
            <div className="text-center py-12">
              <ShoppingCart className="h-16 w-16 mx-auto mb-4 text-muted-foreground" />
              <h2 className="text-xl font-semibold mb-2">カートは空です</h2>
              <p className="text-muted-foreground mb-4">
                お気に入りの弁当を追加してください
              </p>
              <Button onClick={() => router.push('/menus')}>
                弁当を探す
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold">カート</h1>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* カート内容 */}
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Utensils className="h-5 w-5" />
                注文内容
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {items.map((item) => (
                <div key={item.id} className="flex items-center gap-4 p-4 border rounded-lg">
                  <div className="w-16 h-16 bg-muted rounded-lg flex items-center justify-center flex-shrink-0">
                    <Utensils className="h-6 w-6 text-muted-foreground" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-medium truncate">{item.menu.name}</h3>
                    <p className="text-sm text-muted-foreground">{item.menu.vendor?.name}</p>
                    <p className="text-primary font-medium">{formatPrice(item.menu.price)}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="icon"
                      onClick={() => updateQuantity(item.id, item.quantity - 1)}
                    >
                      <Minus className="h-4 w-4" />
                    </Button>
                    <span className="w-8 text-center font-medium">{item.quantity}</span>
                    <Button
                      variant="outline"
                      size="icon"
                      onClick={() => updateQuantity(item.id, item.quantity + 1)}
                    >
                      <Plus className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => removeItem(item.id)}
                      className="text-destructive"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* 配達情報 */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MapPin className="h-5 w-5" />
                配達情報
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="date">配達日</Label>
                  <Input
                    id="date"
                    type="date"
                    min={minDate}
                    value={deliveryDate || ''}
                    onChange={(e) => setDeliveryInfo({ date: e.target.value })}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="time">配達時間</Label>
                  <Input
                    id="time"
                    type="time"
                    value={deliveryTime || ''}
                    onChange={(e) => setDeliveryInfo({ time: e.target.value })}
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="address">配達先住所</Label>
                <Input
                  id="address"
                  placeholder="例: 東京都渋谷区渋谷1-1-1 テックビル 5F"
                  value={deliveryAddress}
                  onChange={(e) => setDeliveryInfo({ address: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="notes">備考（任意）</Label>
                <Input
                  id="notes"
                  placeholder="アレルギー対応、特別な要望など"
                  value={notes}
                  onChange={(e) => setDeliveryInfo({ notes: e.target.value })}
                />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* 注文サマリー */}
        <div>
          <Card className="sticky top-24">
            <CardHeader>
              <CardTitle>注文サマリー</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span>小計</span>
                  <span>{formatPrice(totalAmount)}</span>
                </div>
                <div className="flex justify-between text-green-600">
                  <span>補助金適用</span>
                  <span>-{formatPrice(calculation?.subsidy_to_use || 0)}</span>
                </div>
                <div className="border-t pt-2 flex justify-between font-semibold text-lg">
                  <span>お支払い金額</span>
                  <span className="text-primary">
                    {formatPrice(calculation?.self_payment || totalAmount)}
                  </span>
                </div>
              </div>

              <div className="bg-muted p-3 rounded-lg text-sm">
                <div className="flex justify-between mb-1">
                  <span>補助金残高</span>
                  <span>{formatPrice(user?.subsidy_remaining || 0)}</span>
                </div>
                <div className="flex justify-between text-muted-foreground">
                  <span>注文後の残高</span>
                  <span>{formatPrice(calculation?.remaining_after || 0)}</span>
                </div>
              </div>
            </CardContent>
            <CardFooter className="flex-col gap-2">
              <Button 
                className="w-full" 
                size="lg"
                onClick={handleOrder}
                disabled={createOrder.isPending}
              >
                {createOrder.isPending ? '注文中...' : '注文を確定する'}
              </Button>
              <Button 
                variant="outline" 
                className="w-full"
                onClick={clearCart}
              >
                カートを空にする
              </Button>
            </CardFooter>
          </Card>
        </div>
      </div>
    </div>
  )
}

