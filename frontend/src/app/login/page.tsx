'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import * as z from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card'
import { useToast } from '@/components/ui/use-toast'
import { useAuthStore } from '@/stores/auth-store'
import { authApi } from '@/lib/api'
import { Utensils } from 'lucide-react'

const loginSchema = z.object({
  email: z.string().email('有効なメールアドレスを入力してください'),
  password: z.string().min(1, 'パスワードを入力してください'),
})

type LoginForm = z.infer<typeof loginSchema>

export default function LoginPage() {
  const router = useRouter()
  const { toast } = useToast()
  const { login } = useAuthStore()
  const [isLoading, setIsLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  })

  const onSubmit = async (data: LoginForm) => {
    setIsLoading(true)
    try {
      const tokenResponse = await authApi.login(data.email, data.password)
      
      // トークンを一時的に保存してユーザー情報を取得
      localStorage.setItem('auth-storage', JSON.stringify({
        state: { token: tokenResponse.access_token }
      }))
      
      const user = await authApi.getMe()
      login(tokenResponse.access_token, user)
      
      toast({
        title: 'ログイン成功',
        description: `ようこそ、${user.full_name}さん`,
      })
      
      router.push('/dashboard')
    } catch (error) {
      toast({
        variant: 'destructive',
        title: 'ログイン失敗',
        description: 'メールアドレスまたはパスワードが正しくありません',
      })
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-orange-50 to-amber-100 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="mx-auto mb-4 w-16 h-16 bg-primary rounded-full flex items-center justify-center">
            <Utensils className="w-8 h-8 text-white" />
          </div>
          <CardTitle className="text-2xl">Bento Delivery</CardTitle>
          <CardDescription>
            企業向け弁当デリバリープラットフォーム
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">メールアドレス</Label>
              <Input
                id="email"
                type="email"
                placeholder="example@company.co.jp"
                {...register('email')}
              />
              {errors.email && (
                <p className="text-sm text-destructive">{errors.email.message}</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">パスワード</Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••••"
                {...register('password')}
              />
              {errors.password && (
                <p className="text-sm text-destructive">{errors.password.message}</p>
              )}
            </div>
          </CardContent>
          <CardFooter className="flex-col gap-4">
            <Button type="submit" className="w-full" disabled={isLoading}>
              {isLoading ? 'ログイン中...' : 'ログイン'}
            </Button>
            <div className="text-center space-y-2">
              <p className="text-sm text-muted-foreground">
                アカウントをお持ちでない方は
              </p>
              <Button
                type="button"
                variant="outline"
                className="w-full"
                onClick={() => router.push('/register')}
              >
                新規アカウント作成
              </Button>
              <p className="text-xs text-muted-foreground mt-2">
                テストアカウント: tanaka@techcompany.co.jp / password123
              </p>
            </div>
          </CardFooter>
        </form>
      </Card>
    </div>
  )
}

