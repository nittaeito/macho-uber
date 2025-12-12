'use client'

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { bentoApi, favoriteApi } from '@/lib/api'
import { useCartStore } from '@/stores/cart-store'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { 
  ArrowLeft,
  Heart,
  ShoppingCart,
  Star,
  Utensils,
  Clock,
  AlertTriangle,
  Flame
} from 'lucide-react'

export default function MenuDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const { addItem } = useCartStore()

  const { data: menu, isLoading } = useQuery({
    queryKey: ['menu', params.id],
    queryFn: () => bentoApi.getMenu(params.id),
  })

  const toggleFavorite = useMutation({
    mutationFn: () => favoriteApi.toggle(params.id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['menu', params.id] })
      toast({
        title: data.is_favorite ? 'お気に入りに追加しました' : 'お気に入りから削除しました',
      })
    },
  })

  const handleAddToCart = () => {
    if (menu) {
      addItem(menu)
      toast({
        title: 'カートに追加しました',
        description: menu.name,
      })
    }
  }

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    )
  }

  if (!menu) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">メニューが見つかりませんでした</p>
        <Button onClick={() => router.push('/menus')} className="mt-4">
          メニュー一覧に戻る
        </Button>
      </div>
    )
  }

  const dayNames = ['日', '月', '火', '水', '木', '金', '土']
  const availableDays = menu.available_days?.map(d => dayNames[d]).join('、') || '月〜金'

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <Button variant="ghost" onClick={() => router.back()}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        戻る
      </Button>

      <div className="grid gap-6 md:grid-cols-2">
        {/* 画像 */}
        <div className="relative aspect-square bg-muted rounded-lg flex items-center justify-center">
          <Utensils className="h-24 w-24 text-muted-foreground" />
          <Button
            variant="ghost"
            size="icon"
            className="absolute top-4 right-4 bg-white/80 hover:bg-white h-12 w-12"
            onClick={() => toggleFavorite.mutate()}
          >
            <Heart 
              className={`h-6 w-6 ${menu.is_favorite ? 'fill-red-500 text-red-500' : ''}`} 
            />
          </Button>
        </div>

        {/* 詳細 */}
        <div className="space-y-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Badge variant="secondary">{menu.category}</Badge>
              <div className="flex items-center gap-1">
                <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                <span className="font-medium">{menu.vendor?.rating || 0}</span>
              </div>
            </div>
            <h1 className="text-3xl font-bold">{menu.name}</h1>
            <p className="text-muted-foreground mt-2">{menu.vendor?.name}</p>
          </div>

          <p className="text-lg">{menu.description}</p>

          <div className="flex items-baseline gap-2">
            <span className="text-4xl font-bold text-primary">
              {formatPrice(menu.price)}
            </span>
            <span className="text-muted-foreground">(税込)</span>
          </div>

          <div className="grid grid-cols-2 gap-4">
            {menu.calories && (
              <Card>
                <CardContent className="flex items-center gap-3 p-4">
                  <Flame className="h-6 w-6 text-orange-500" />
                  <div>
                    <p className="text-2xl font-bold">{menu.calories}</p>
                    <p className="text-sm text-muted-foreground">kcal</p>
                  </div>
                </CardContent>
              </Card>
            )}
            <Card>
              <CardContent className="flex items-center gap-3 p-4">
                <Clock className="h-6 w-6 text-blue-500" />
                <div>
                  <p className="font-medium">{availableDays}</p>
                  <p className="text-sm text-muted-foreground">販売日</p>
                </div>
              </CardContent>
            </Card>
          </div>

          {menu.allergens && menu.allergens.length > 0 && (
            <Card className="border-yellow-200 bg-yellow-50">
              <CardContent className="p-4">
                <div className="flex items-start gap-3">
                  <AlertTriangle className="h-5 w-5 text-yellow-600 mt-0.5" />
                  <div>
                    <p className="font-medium text-yellow-800">アレルギー情報</p>
                    <div className="flex flex-wrap gap-2 mt-2">
                      {menu.allergens.map((allergen) => (
                        <Badge key={allergen} variant="outline" className="border-yellow-600 text-yellow-800">
                          {allergen}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          <Button 
            size="lg" 
            className="w-full" 
            onClick={handleAddToCart}
            disabled={!menu.is_available}
          >
            <ShoppingCart className="mr-2 h-5 w-5" />
            {menu.is_available ? 'カートに追加' : '現在販売停止中'}
          </Button>
        </div>
      </div>

      {/* 店舗情報 */}
      {menu.vendor && (
        <Card>
          <CardContent className="p-6">
            <h2 className="text-xl font-bold mb-4">店舗情報</h2>
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 bg-muted rounded-lg flex items-center justify-center">
                <Utensils className="h-8 w-8 text-muted-foreground" />
              </div>
              <div>
                <h3 className="font-semibold text-lg">{menu.vendor.name}</h3>
                <p className="text-muted-foreground">{menu.vendor.description}</p>
                <div className="flex items-center gap-2 mt-2">
                  <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                  <span>{menu.vendor.rating}</span>
                  {menu.vendor.delivery_fee > 0 && (
                    <span className="text-muted-foreground">
                      • 配達料 {formatPrice(menu.vendor.delivery_fee)}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

