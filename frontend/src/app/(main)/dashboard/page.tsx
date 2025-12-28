'use client'

import { useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import { useAuthStore } from '@/stores/auth-store'
import { bentoApi, orderApi, authApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { formatPrice, formatDate } from '@/lib/utils'
import { 
  Wallet, 
  TrendingUp, 
  Clock, 
  ChevronRight,
  Utensils,
  Star,
  Award,
  Zap
} from 'lucide-react'

const statusLabels: Record<string, { label: string; variant: 'default' | 'secondary' | 'success' | 'warning' | 'destructive' }> = {
  pending: { label: '確認待ち', variant: 'warning' },
  confirmed: { label: '確認済み', variant: 'default' },
  preparing: { label: '調理中', variant: 'secondary' },
  delivered: { label: '配達完了', variant: 'success' },
  cancelled: { label: 'キャンセル', variant: 'destructive' },
}

const machoLevelNames: Record<number, string> = {
  1: "ヒョロガリ",
  2: "普通体型",
  3: "細マッチョ",
  4: "マッチョ",
  5: "ゴリマッチョ"
}

const machoLevelColors: Record<number, string> = {
  1: "bg-gray-400",
  2: "bg-blue-400",
  3: "bg-green-400",
  4: "bg-orange-400",
  5: "bg-red-500"
}

export default function DashboardPage() {
  const { user } = useAuthStore()

  const { data: menus } = useQuery({
    queryKey: ['menus', 'recommended'],
    queryFn: () => bentoApi.getMenus(),
  })

  const { data: orders } = useQuery({
    queryKey: ['orders', 'recent'],
    queryFn: () => orderApi.getMyOrders(),
  })

  const { data: budgetInfo } = useQuery({
    queryKey: ['budget', 'info'],
    queryFn: () => authApi.getBudgetInfo(),
    enabled: !!user,
  })

  const { data: machoLevelInfo } = useQuery({
    queryKey: ['macho-level', 'info'],
    queryFn: () => authApi.getMachoLevelInfo(),
    enabled: !!user,
  })

  const recentOrders = orders?.slice(0, 3) || []
  const recommendedMenus = menus?.slice(0, 4) || []

  const subsidyPercentage = user ? Math.round((user.subsidy_used / user.subsidy_total) * 100) : 0

  return (
    <div className="space-y-6">
      {/* ウェルカムセクション */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">こんにちは、{user?.full_name}さん</h1>
          <p className="text-muted-foreground">今日のお弁当を選びましょう</p>
        </div>
        <Link href="/menus">
          <Button size="lg">
            <Utensils className="mr-2 h-5 w-5" />
            弁当を注文する
          </Button>
        </Link>
      </div>

      {/* マッチョレベルカード */}
      {machoLevelInfo && (
        <Card className="bg-gradient-to-br from-orange-500/10 to-red-500/10 border-orange-200">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">マッチョレベル</CardTitle>
            <Award className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-3">
              <div className={`w-16 h-16 rounded-full ${machoLevelColors[machoLevelInfo.level] || 'bg-gray-400'} flex items-center justify-center text-white text-2xl font-bold`}>
                {machoLevelInfo.level}
              </div>
              <div>
                <div className="text-xl font-bold">
                  {machoLevelInfo.level_name}
                </div>
                <p className="text-xs text-muted-foreground mt-1">
                  完了注文数: {machoLevelInfo.total_orders}回
                </p>
                {machoLevelInfo.next_level_threshold && (
                  <p className="text-xs text-muted-foreground">
                    次レベルまで: {machoLevelInfo.next_level_threshold - machoLevelInfo.total_orders}回
                  </p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* 月次予算・食事権カード */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card className="bg-gradient-to-br from-primary/10 to-primary/5">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">今月の予算残額</CardTitle>
            <Wallet className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-primary">
              {formatPrice(budgetInfo?.remaining_budget || 0)}
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {formatPrice(budgetInfo?.total_budget || 7000)} 中
            </p>
            <div className="mt-3 h-2 rounded-full bg-primary/20">
              <div 
                className="h-full rounded-full bg-primary transition-all"
                style={{ width: `${budgetInfo ? Math.round((budgetInfo.remaining_budget / budgetInfo.total_budget) * 100) : 100}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-green-500/10 to-green-600/10 border-green-200">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">残り食事権</CardTitle>
            <Zap className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-green-600">
              {budgetInfo?.remaining_meals || 0}回
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {budgetInfo?.order_count || 0}回注文済み
            </p>
            <p className="text-xs text-muted-foreground">
              （1回あたり約1,000円換算）
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">今月の利用額</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">
              {formatPrice(budgetInfo?.used_amount || 0)}
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {budgetInfo ? Math.round((budgetInfo.used_amount / budgetInfo.total_budget) * 100) : 0}% 使用済み
            </p>
          </CardContent>
        </Card>
      </div>

      {/* 最近の注文 */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>最近の注文</CardTitle>
          <Link href="/orders">
            <Button variant="ghost" size="sm">
              すべて見る
              <ChevronRight className="ml-1 h-4 w-4" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          {recentOrders.length > 0 ? (
            <div className="space-y-4">
              {recentOrders.map((order) => (
                <Link key={order.id} href={`/orders/${order.id}`}>
                  <div className="flex items-center justify-between p-4 rounded-lg border hover:bg-muted/50 transition-colors">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-muted rounded-lg flex items-center justify-center">
                        <Utensils className="h-6 w-6 text-muted-foreground" />
                      </div>
                      <div>
                        <p className="font-medium">{order.vendor?.name}</p>
                        <p className="text-sm text-muted-foreground">
                          {formatDate(order.delivery_date)} {order.delivery_time.slice(0, 5)}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <Badge variant={statusLabels[order.status]?.variant}>
                        {statusLabels[order.status]?.label}
                      </Badge>
                      <p className="text-sm font-medium mt-1">
                        {formatPrice(order.total_amount)}
                      </p>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <Utensils className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>まだ注文がありません</p>
              <Link href="/menus">
                <Button className="mt-4">初めての注文をする</Button>
              </Link>
            </div>
          )}
        </CardContent>
      </Card>

      {/* おすすめメニュー */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>おすすめメニュー</CardTitle>
          <Link href="/menus">
            <Button variant="ghost" size="sm">
              すべて見る
              <ChevronRight className="ml-1 h-4 w-4" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {recommendedMenus.map((menu) => (
              <Link key={menu.id} href={`/menus/${menu.id}`}>
                <div className="group rounded-lg border overflow-hidden hover:shadow-md transition-shadow">
                  <div className="aspect-video bg-muted flex items-center justify-center">
                    <Utensils className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <div className="p-4">
                    <div className="flex items-center gap-1 mb-1">
                      <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                      <span className="text-sm">{menu.vendor?.rating || 0}</span>
                    </div>
                    <h3 className="font-medium group-hover:text-primary transition-colors">
                      {menu.name}
                    </h3>
                    <p className="text-sm text-muted-foreground line-clamp-1">
                      {menu.vendor?.name}
                    </p>
                    <p className="text-lg font-bold text-primary mt-2">
                      {formatPrice(menu.price)}
                    </p>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

