'use client'

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { restaurantApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { formatPrice } from '@/lib/utils'
import { DollarSign, Package, TrendingUp, Star, ArrowLeft } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useRouter } from 'next/navigation'

export default function RestaurantSalesPage() {
  const router = useRouter()
  const [period, setPeriod] = useState<'week' | 'month'>('month')

  const { data: sales, isLoading } = useQuery({
    queryKey: ['restaurant', 'sales', period],
    queryFn: () => restaurantApi.getSalesStats(period),
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => router.back()}>
            <ArrowLeft className="mr-2 h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">売上統計</h1>
            <p className="text-muted-foreground">売上データを確認できます</p>
          </div>
        </div>
        <Select value={period} onValueChange={(v: any) => setPeriod(v)}>
          <SelectTrigger className="w-[180px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="week">今週</SelectItem>
            <SelectItem value="month">今月</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
        </div>
      ) : sales ? (
        <>
          <div className="grid gap-4 md:grid-cols-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">総売上</CardTitle>
                <DollarSign className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-primary">
                  {formatPrice(sales.total_sales || 0)}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">注文数</CardTitle>
                <Package className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">{sales.order_count || 0}</div>
                <p className="text-xs text-muted-foreground">件</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">平均客単価</CardTitle>
                <TrendingUp className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">
                  {formatPrice(sales.average_order_value || 0)}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">平均評価</CardTitle>
                <Star className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">
                  {sales.average_rating ? `★${sales.average_rating.toFixed(1)}` : '-'}
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>手数料</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold text-destructive">
                  -{formatPrice(sales.platform_fee || 0)}
                </p>
                <p className="text-sm text-muted-foreground">プラットフォーム手数料 (10%)</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>純売上</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold text-primary">
                  {formatPrice(sales.net_sales || 0)}
                </p>
                <p className="text-sm text-muted-foreground">手数料差引後</p>
              </CardContent>
            </Card>
          </div>

          {/* 人気メニュー */}
          {sales.popular_menus && sales.popular_menus.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>人気メニュー TOP5</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {sales.popular_menus.map((menu: any, index: number) => (
                    <div key={index} className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className="text-lg font-bold text-muted-foreground w-6">
                          {index + 1}
                        </span>
                        <span>{menu.name}</span>
                      </div>
                      <Badge variant="secondary">{menu.count} 件</Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </>
      ) : null}
    </div>
  )
}

