'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/auth-store'
import { communityApi } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { useToast } from '@/components/ui/use-toast'
import { formatDate } from '@/lib/utils'
import { 
  Heart, 
  MessageCircle, 
  Send, 
  UserPlus, 
  UserMinus,
  Image as ImageIcon,
  TrendingUp
} from 'lucide-react'

export default function CommunityPage() {
  const { user } = useAuthStore()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const [newPostContent, setNewPostContent] = useState('')
  const [commentTexts, setCommentTexts] = useState<Record<string, string>>({})

  const { data: posts, isLoading } = useQuery({
    queryKey: ['community', 'posts'],
    queryFn: () => communityApi.getPosts(),
  })

  const { data: following } = useQuery({
    queryKey: ['community', 'following'],
    queryFn: () => communityApi.getFollowing(),
    enabled: !!user,
  })

  const createPost = useMutation({
    mutationFn: (content: string) => communityApi.createPost({ content }),
    onSuccess: () => {
      setNewPostContent('')
      queryClient.invalidateQueries({ queryKey: ['community', 'posts'] })
      toast({
        title: '投稿しました',
        description: '投稿が公開されました',
      })
    },
    onError: (error: Error) => {
      toast({
        variant: 'destructive',
        title: '投稿に失敗しました',
        description: error.message,
      })
    },
  })

  const toggleLike = useMutation({
    mutationFn: (postId: string) => communityApi.toggleLike(postId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['community', 'posts'] })
    },
  })

  const addComment = useMutation({
    mutationFn: ({ postId, content }: { postId: string; content: string }) =>
      communityApi.addComment(postId, { content }),
    onSuccess: (_, variables) => {
      setCommentTexts({ ...commentTexts, [variables.postId]: '' })
      queryClient.invalidateQueries({ queryKey: ['community', 'posts'] })
      toast({
        title: 'コメントを追加しました',
      })
    },
  })

  const toggleFollow = useMutation({
    mutationFn: (employeeId: string) => communityApi.toggleFollow(employeeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['community', 'following'] })
    },
  })

  const handlePostSubmit = () => {
    if (!newPostContent.trim()) {
      toast({
        variant: 'destructive',
        title: 'エラー',
        description: '投稿内容を入力してください',
      })
      return
    }
    createPost.mutate(newPostContent)
  }

  const handleCommentSubmit = (postId: string) => {
    const content = commentTexts[postId] || ''
    if (!content.trim()) {
      toast({
        variant: 'destructive',
        title: 'エラー',
        description: 'コメントを入力してください',
      })
      return
    }
    addComment.mutate({ postId, content })
  }

  const isFollowing = (employeeId: string) => {
    return following?.some(f => f.following_id === employeeId) || false
  }

  if (isLoading) {
    return <div className="flex items-center justify-center p-8">読み込み中...</div>
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">マッチョフレンズ</h1>
          <p className="text-muted-foreground">みんなの食事をシェアしよう！</p>
        </div>
      </div>

      {/* 新規投稿 */}
      <Card>
        <CardHeader>
          <CardTitle>新規投稿</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Textarea
            placeholder="今日の食事をシェアしよう..."
            value={newPostContent}
            onChange={(e) => setNewPostContent(e.target.value)}
            rows={4}
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" size="sm">
              <ImageIcon className="mr-2 h-4 w-4" />
              画像を追加
            </Button>
            <Button 
              onClick={handlePostSubmit}
              disabled={createPost.isPending}
            >
              <Send className="mr-2 h-4 w-4" />
              投稿する
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* 投稿一覧 */}
      <div className="space-y-4">
        {posts && posts.length > 0 ? (
          posts.map((post) => (
            <Card key={post.id}>
              <CardContent className="p-6">
                <div className="flex items-start gap-4">
                  <Avatar>
                    <AvatarImage src={post.employee?.avatar_url} />
                    <AvatarFallback>
                      {post.employee?.full_name?.charAt(0) || 'U'}
                    </AvatarFallback>
                  </Avatar>
                  <div className="flex-1 space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <p className="font-medium">{post.employee?.full_name}</p>
                          {post.employee?.macho_level && (
                            <Badge variant="secondary">
                              Lv.{post.employee.macho_level} {post.employee.macho_level_name}
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {formatDate(post.created_at)}
                        </p>
                      </div>
                      {post.employee_id !== user?.id && (
                        <Button
                          variant={isFollowing(post.employee_id) ? "outline" : "default"}
                          size="sm"
                          onClick={() => toggleFollow.mutate(post.employee_id)}
                        >
                          {isFollowing(post.employee_id) ? (
                            <>
                              <UserMinus className="mr-2 h-4 w-4" />
                              フォロー解除
                            </>
                          ) : (
                            <>
                              <UserPlus className="mr-2 h-4 w-4" />
                              フォロー
                            </>
                          )}
                        </Button>
                      )}
                    </div>

                    <p className="whitespace-pre-wrap">{post.content}</p>

                    {post.image_url && (
                      <div className="rounded-lg overflow-hidden border">
                        <img 
                          src={post.image_url} 
                          alt="投稿画像" 
                          className="w-full h-auto"
                        />
                      </div>
                    )}

                    <div className="flex items-center gap-4 pt-2 border-t">
                      <Button
                        variant={post.is_liked ? "default" : "ghost"}
                        size="sm"
                        onClick={() => toggleLike.mutate(post.id)}
                      >
                        <Heart 
                          className={`mr-2 h-4 w-4 ${post.is_liked ? 'fill-current' : ''}`}
                        />
                        {post.likes_count}
                      </Button>
                      <Button variant="ghost" size="sm">
                        <MessageCircle className="mr-2 h-4 w-4" />
                        {post.comments_count}
                      </Button>
                    </div>

                    {/* コメントセクション */}
                    <div className="space-y-2 pt-2 border-t">
                      {post.comments && post.comments.length > 0 && (
                        <div className="space-y-2">
                          {post.comments.map((comment) => (
                            <div key={comment.id} className="flex gap-2">
                              <Avatar className="h-6 w-6">
                                <AvatarFallback>
                                  {comment.employee?.full_name?.charAt(0) || 'U'}
                                </AvatarFallback>
                              </Avatar>
                              <div className="flex-1">
                                <p className="text-sm">
                                  <span className="font-medium">{comment.employee?.full_name}</span>
                                  {' '}
                                  <span className="text-muted-foreground">{comment.content}</span>
                                </p>
                                <p className="text-xs text-muted-foreground">
                                  {formatDate(comment.created_at)}
                                </p>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                      <div className="flex gap-2">
                        <Textarea
                          placeholder="コメントを入力..."
                          value={commentTexts[post.id] || ''}
                          onChange={(e) => 
                            setCommentTexts({ ...commentTexts, [post.id]: e.target.value })
                          }
                          rows={1}
                          className="flex-1"
                        />
                        <Button
                          size="sm"
                          onClick={() => handleCommentSubmit(post.id)}
                          disabled={addComment.isPending}
                        >
                          <Send className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))
        ) : (
          <Card>
            <CardContent className="p-8 text-center text-muted-foreground">
              <TrendingUp className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>まだ投稿がありません</p>
              <p className="text-sm mt-2">最初の投稿をしてみましょう！</p>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}

