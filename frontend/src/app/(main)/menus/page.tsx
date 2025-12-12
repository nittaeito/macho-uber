'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Link from 'next/link'
import { bentoApi, favoriteApi, BentoMenu } from '@/lib/api'
import { useCartStore } from '@/stores/cart-store'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { 
  Search, 
  Star, 
  Heart,
  ShoppingCart,
  Utensils,
  Filter
} from 'lucide-react'

export default function MenusPage() {
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const { addItem } = useCartStore()
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState<string>('all')
  const [vendorId, setVendorId] = useState<string>('all')

  const { data: menus, isLoading } = useQuery({
    queryKey: ['menus', { search, category, vendor_id: vendorId }],
    queryFn: () => bentoApi.getMenus({ 
      search: search || undefined, 
      category: category === 'all' ? undefined : category,
      vendor_id: vendorId === 'all' ? undefined : vendorId 
    }),
  })

  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: () => bentoApi.getCategories(),
  })

  const { data: vendors } = useQuery({
    queryKey: ['vendors'],
    queryFn: () => bentoApi.getVendors(),
  })

  const toggleFavorite = useMutation({
    mutationFn: (menuId: string) => favoriteApi.toggle(menuId),
    onSuccess: (data, menuId) => {
      queryClient.invalidateQueries({ queryKey: ['menus'] })
      toast({
        title: data.is_favorite ? 'お気に入りに追加しました' : 'お気に入りから削除しました',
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

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">弁当を探す</h1>
        <p className="text-muted-foreground">お好みの弁当を見つけましょう</p>
      </div>

      {/* フィルター */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="メニュー名で検索..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select value={category} onValueChange={setCategory}>
              <SelectTrigger className="w-full md:w-[180px]">
                <SelectValue placeholder="カテゴリ" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">すべて</SelectItem>
                {categories?.map((cat) => (
                  <SelectItem key={cat} value={cat}>{cat}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={vendorId} onValueChange={setVendorId}>
              <SelectTrigger className="w-full md:w-[200px]">
                <SelectValue placeholder="店舗" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">すべての店舗</SelectItem>
                {vendors?.map((vendor) => (
                  <SelectItem key={vendor.id} value={vendor.id}>{vendor.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* メニュー一覧 */}
      {isLoading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
        </div>
      ) : menus && menus.length > 0 ? (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {menus.map((menu) => (
            <Card key={menu.id} className="group overflow-hidden">
              <div className="relative aspect-video bg-muted flex items-center justify-center">
                <Utensils className="h-12 w-12 text-muted-foreground" />
                <Button
                  variant="ghost"
                  size="icon"
                  className="absolute top-2 right-2 bg-white/80 hover:bg-white"
                  onClick={() => toggleFavorite.mutate(menu.id)}
                >
                  <Heart 
                    className={`h-5 w-5 ${menu.is_favorite ? 'fill-red-500 text-red-500' : ''}`} 
                  />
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
                <p className="text-sm text-muted-foreground line-clamp-2 mt-2">
                  {menu.description}
                </p>
                
                {menu.allergens && menu.allergens.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-2">
                    {menu.allergens.map((allergen) => (
                      <Badge key={allergen} variant="outline" className="text-xs">
                        {allergen}
                      </Badge>
                    ))}
                  </div>
                )}

                <div className="flex items-center justify-between mt-4">
                  <div>
                    <p className="text-2xl font-bold text-primary">
                      {formatPrice(menu.price)}
                    </p>
                    {menu.calories && (
                      <p className="text-xs text-muted-foreground">
                        {menu.calories} kcal
                      </p>
                    )}
                  </div>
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
        <div className="text-center py-12">
          <Utensils className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
          <p className="text-muted-foreground">
            該当するメニューが見つかりませんでした
          </p>
        </div>
      )}
    </div>
  )
}

