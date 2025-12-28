'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { restaurantApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/components/ui/use-toast'
import { formatPrice } from '@/lib/utils'
import { Utensils, Plus, Edit, Trash2, ArrowLeft } from 'lucide-react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'

export default function RestaurantMenuPage() {
  const router = useRouter()
  const { toast } = useToast()
  const queryClient = useQueryClient()

  const { data: menus, isLoading } = useQuery({
    queryKey: ['restaurant', 'menu'],
    queryFn: () => restaurantApi.getMenus(),
  })

  const updateStockMutation = useMutation({
    mutationFn: ({ menuId, isAvailable }: { menuId: string; isAvailable: boolean }) =>
      restaurantApi.updateMenuStock(menuId, isAvailable),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'menu'] })
      toast({ title: '在庫状況を更新しました' })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (menuId: string) => restaurantApi.deleteMenu(menuId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'menu'] })
      toast({ title: 'メニューを削除しました' })
    },
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => router.back()}>
            <ArrowLeft className="mr-2 h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">メニュー管理</h1>
            <p className="text-muted-foreground">メニューの追加・編集・削除ができます</p>
          </div>
        </div>
        <Button>
          <Plus className="mr-2 h-4 w-4" />
          新規メニュー追加
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
        </div>
      ) : menus && menus.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {menus.map((menu: any) => (
            <Card key={menu.id} className="hover:shadow-md transition-shadow">
              <CardContent className="p-6">
                <div className="space-y-4">
                  {menu.image_url ? (
                    <img 
                      src={menu.image_url} 
                      alt={menu.name}
                      className="w-full h-48 object-cover rounded-lg"
                    />
                  ) : (
                    <div className="w-full h-48 bg-muted rounded-lg flex items-center justify-center">
                      <Utensils className="h-12 w-12 text-muted-foreground" />
                    </div>
                  )}
                  
                  <div>
                    <h3 className="font-semibold text-lg mb-2">{menu.name}</h3>
                    {menu.description && (
                      <p className="text-sm text-muted-foreground mb-2">{menu.description}</p>
                    )}
                    <p className="text-xl font-bold mb-3">{formatPrice(menu.price)}</p>
                    
                    <div className="flex items-center justify-between">
                      <Badge variant={menu.is_available ? 'default' : 'secondary'}>
                        {menu.is_available ? '在庫あり' : '在庫切れ'}
                      </Badge>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => updateStockMutation.mutate({
                            menuId: menu.id,
                            isAvailable: !menu.is_available
                          })}
                        >
                          {menu.is_available ? '在庫切れ' : '在庫復活'}
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="destructive"
                          size="sm"
                          onClick={() => {
                            if (confirm('このメニューを削除しますか？')) {
                              deleteMutation.mutate(menu.id)
                            }
                          }}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center">
              <Utensils className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
              <p className="text-muted-foreground mb-4">メニューがありません</p>
              <Button>
                <Plus className="mr-2 h-4 w-4" />
                新規メニュー追加
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

