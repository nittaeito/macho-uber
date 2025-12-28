'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/stores/auth-store'
import { useCartStore } from '@/stores/cart-store'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  Utensils, 
  ShoppingCart, 
  User, 
  LogOut, 
  Settings,
  Heart,
  ClipboardList
} from 'lucide-react'
import { formatPrice } from '@/lib/utils'

export function Header() {
  const router = useRouter()
  const { user, logout } = useAuthStore()
  const { getItemCount } = useCartStore()
  const itemCount = getItemCount()

  const handleLogout = () => {
    logout()
    router.push('/login')
  }

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center justify-between">
        <div className="flex items-center gap-6">
          <Link href="/dashboard" className="flex items-center gap-2">
            <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center">
              <Utensils className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold text-lg hidden sm:inline">Bento Delivery</span>
          </Link>
          
          <nav className="flex items-center gap-4">
            {user?.user_type === 'macho_staff' ? (
              <>
                <Link href="/delivery" className="text-sm font-medium hover:text-primary transition-colors">
                  配達ダッシュボード
                </Link>
                <Link href="/delivery/history" className="text-sm font-medium hover:text-primary transition-colors">
                  配達履歴
                </Link>
                <Link href="/delivery/earnings" className="text-sm font-medium hover:text-primary transition-colors">
                  売上統計
                </Link>
              </>
            ) : user?.user_type === 'restaurant_owner' ? (
              <>
                <Link href="/restaurant" className="text-sm font-medium hover:text-primary transition-colors">
                  ダッシュボード
                </Link>
                <Link href="/restaurant/orders" className="text-sm font-medium hover:text-primary transition-colors">
                  注文管理
                </Link>
                <Link href="/restaurant/menu" className="text-sm font-medium hover:text-primary transition-colors">
                  メニュー管理
                </Link>
                <Link href="/restaurant/sales" className="text-sm font-medium hover:text-primary transition-colors">
                  売上統計
                </Link>
              </>
            ) : (
              <>
                <Link href="/dashboard" className="text-sm font-medium hover:text-primary transition-colors">
                  ホーム
                </Link>
                <Link href="/menus" className="text-sm font-medium hover:text-primary transition-colors">
                  弁当を探す
                </Link>
                <Link href="/orders" className="text-sm font-medium hover:text-primary transition-colors">
                  注文履歴
                </Link>
                {user?.role !== 'employee' && (
                  <Link href="/admin" className="text-sm font-medium hover:text-primary transition-colors">
                    管理画面
                  </Link>
                )}
              </>
            )}
          </nav>
        </div>

        <div className="flex items-center gap-4">
          {user && (
            <div className="hidden md:flex items-center gap-2 text-sm">
              <span className="text-muted-foreground">補助金残高:</span>
              <span className="font-bold text-primary">
                {formatPrice(user.subsidy_remaining)}
              </span>
            </div>
          )}

          <Link href="/favorites">
            <Button variant="ghost" size="icon">
              <Heart className="h-5 w-5" />
            </Button>
          </Link>

          <Link href="/cart" className="relative">
            <Button variant="ghost" size="icon">
              <ShoppingCart className="h-5 w-5" />
              {itemCount > 0 && (
                <Badge className="absolute -top-1 -right-1 h-5 w-5 flex items-center justify-center p-0 text-xs">
                  {itemCount}
                </Badge>
              )}
            </Button>
          </Link>

          <div className="flex items-center gap-2">
            <div className="hidden sm:block text-right">
              <p className="text-sm font-medium">{user?.full_name}</p>
              <p className="text-xs text-muted-foreground">{user?.email}</p>
            </div>
            <Button variant="ghost" size="icon" onClick={handleLogout}>
              <LogOut className="h-5 w-5" />
            </Button>
          </div>
        </div>
      </div>
    </header>
  )
}

