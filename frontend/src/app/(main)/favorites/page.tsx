'use client'

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Link from 'next/link'
import { favoriteApi, BentoMenu } from '@/lib/api'
import { useCartStore } from '@/stores/cart-store'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { 
  Heart,
  ShoppingCart,
  Utensils,
  Star
} from 'lucide-react'

export default function FavoritesPage() {
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const { addItem } = useCartStore()

  const { data: favorites, isLoading } = useQuery({
    queryKey: ['favorites'],
    queryFn: () => favoriteApi.getMyFavorites(),
  })

  const removeFavorite = useMutation({
    mutationFn: (menuId: string) => favoriteApi.toggle(menuId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['favorites'] })
      toast({
        title: 'お気に入りから削除しました',
      })
    },
  })

  const handleAddToCart = (menu: BentoMenu) => {
    addItem(menu)
    toast({
      title: 'カートに追加しました',
      description: menu.name,
    })
  }

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">お気に入り</h1>
        <p className="text-muted-foreground">お気に入りに登録したメニュー</p>
      </div>

      {favorites && favorites.length > 0 ? (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {favorites.map(({ bento_menu: menu }) => (
            <Card key={menu.id} className="group overflow-hidden">
              <div className="relative aspect-video bg-muted flex items-center justify-center">
                <Utensils className="h-12 w-12 text-muted-foreground" />
                <Button
                  variant="ghost"
                  size="icon"
                  className="absolute top-2 right-2 bg-white/80 hover:bg-white"
                  onClick={() => removeFavorite.mutate(menu.id)}
                >
                  <Heart className="h-5 w-5 fill-red-500 text-red-500" />
                </Button>
              </div>
              <CardContent className="p-4">
                <div className="flex items-center gap-2 mb-2">
                  <Badge variant="secondary">{menu.category}</Badge>
                  <div className="flex items-center gap-1 text-sm">
                    <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                    <span>{menu.vendor?.rating || 0}</span>
                  </div>
                </div>
                <Link href={`/menus/${menu.id}`}>
                  <h3 className="font-semibold text-lg hover:text-primary transition-colors">
                    {menu.name}
                  </h3>
                </Link>
                <p className="text-sm text-muted-foreground mt-1">
                  {menu.vendor?.name}
                </p>
                
                <div className="flex items-center justify-between mt-4">
                  <p className="text-2xl font-bold text-primary">
                    {formatPrice(menu.price)}
                  </p>
                  <Button onClick={() => handleAddToCart(menu)} size="sm">
                    <ShoppingCart className="h-4 w-4 mr-1" />
                    追加
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center">
              <Heart className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
              <p className="text-muted-foreground mb-4">
                お気に入りに登録されたメニューはありません
              </p>
              <Link href="/menus">
                <Button>弁当を探す</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

