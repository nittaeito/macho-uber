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
import { authApi } from '@/lib/api'
import { Utensils, ArrowLeft } from 'lucide-react'
import Link from 'next/link'

const registerSchema = z.object({
  email: z.string().email('有効なメールアドレスを入力してください'),
  password: z.string().min(8, 'パスワードは8文字以上である必要があります'),
  company_code: z.string().min(1, '企業コードを入力してください'),
  full_name: z.string().min(1, '氏名を入力してください'),
  first_name: z.string().optional(),
  last_name: z.string().optional(),
  employee_number: z.string().optional(),
})

type RegisterForm = z.infer<typeof registerSchema>

export default function RegisterPage() {
  const router = useRouter()
  const { toast } = useToast()
  const [isLoading, setIsLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  })

  const onSubmit = async (data: RegisterForm) => {
    setIsLoading(true)
    try {
      await authApi.register({
        email: data.email,
        password: data.password,
        company_code: data.company_code,
        full_name: data.full_name,
        first_name: data.first_name,
        last_name: data.last_name,
        employee_number: data.employee_number,
      })
      
      toast({
        title: 'アカウント作成成功',
        description: 'ログイン画面に移動します',
      })
      
      router.push('/login')
    } catch (error: any) {
      toast({
        variant: 'destructive',
        title: 'アカウント作成失敗',
        description: error.message || 'アカウントの作成に失敗しました',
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
          <CardTitle className="text-2xl">新規アカウント作成</CardTitle>
          <CardDescription>
            企業向け弁当デリバリープラットフォーム
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="company_code">企業コード <span className="text-destructive">*</span></Label>
              <Input
                id="company_code"
                placeholder="COMP-XXXXXX"
                {...register('company_code')}
              />
              {errors.company_code && (
                <p className="text-sm text-destructive">{errors.company_code.message}</p>
              )}
              <p className="text-xs text-muted-foreground">
                企業管理者から提供された企業コードを入力してください
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="email">メールアドレス <span className="text-destructive">*</span></Label>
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
              <Label htmlFor="password">パスワード <span className="text-destructive">*</span></Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••••"
                {...register('password')}
              />
              {errors.password && (
                <p className="text-sm text-destructive">{errors.password.message}</p>
              )}
              <p className="text-xs text-muted-foreground">
                8文字以上で入力してください
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="full_name">氏名 <span className="text-destructive">*</span></Label>
              <Input
                id="full_name"
                placeholder="山田太郎"
                {...register('full_name')}
              />
              {errors.full_name && (
                <p className="text-sm text-destructive">{errors.full_name.message}</p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="last_name">姓（任意）</Label>
                <Input
                  id="last_name"
                  placeholder="山田"
                  {...register('last_name')}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="first_name">名（任意）</Label>
                <Input
                  id="first_name"
                  placeholder="太郎"
                  {...register('first_name')}
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="employee_number">従業員番号（任意）</Label>
              <Input
                id="employee_number"
                placeholder="EMP001"
                {...register('employee_number')}
              />
            </div>
          </CardContent>
          <CardFooter className="flex-col gap-4">
            <Button type="submit" className="w-full" disabled={isLoading}>
              {isLoading ? '作成中...' : 'アカウント作成'}
            </Button>
            <Link href="/login">
              <Button type="button" variant="ghost" className="w-full">
                <ArrowLeft className="mr-2 h-4 w-4" />
                ログイン画面に戻る
              </Button>
            </Link>
          </CardFooter>
        </form>
      </Card>
    </div>
  )
}

