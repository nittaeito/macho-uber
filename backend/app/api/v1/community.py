from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from uuid import UUID

from app.db.database import get_db
from app.models.models import Employee, Post, PostLike, Comment, Follow
from app.schemas.schemas import (
    PostCreate, PostUpdate, PostResponse,
    PostLikeResponse,
    CommentCreate, CommentUpdate, CommentResponse,
    FollowResponse,
    EmployeeResponse
)
from app.core.security import get_current_user

router = APIRouter()


# ===== Posts =====
@router.post("/posts", response_model=PostResponse)
async def create_post(
    post_data: PostCreate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """投稿を作成"""
    post = Post(
        employee_id=current_user.id,
        content=post_data.content,
        image_url=post_data.image_url,
        likes_count=0,
        comments_count=0
    )
    
    db.add(post)
    db.commit()
    db.refresh(post)
    
    # リレーションをロード
    post = db.query(Post).options(
        joinedload(Post.employee)
    ).filter(Post.id == post.id).first()
    
    return post


@router.get("/posts", response_model=List[PostResponse])
async def get_posts(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    employee_id: Optional[UUID] = None,
    current_user: Optional[Employee] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """投稿一覧を取得（タイムライン）"""
    query = db.query(Post).options(
        joinedload(Post.employee)
    ).filter(Post.is_deleted == False)
    
    if employee_id:
        query = query.filter(Post.employee_id == employee_id)
    
    posts = query.order_by(Post.created_at.desc()).offset(skip).limit(limit).all()
    
    return posts


@router.get("/posts/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: UUID,
    db: Session = Depends(get_db)
):
    """投稿詳細を取得"""
    post = db.query(Post).options(
        joinedload(Post.employee)
    ).filter(
        Post.id == post_id,
        Post.is_deleted == False
    ).first()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="投稿が見つかりません"
        )
    
    return post


@router.put("/posts/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: UUID,
    post_data: PostUpdate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """投稿を更新"""
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.employee_id == current_user.id,
        Post.is_deleted == False
    ).first()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="投稿が見つかりません"
        )
    
    if post_data.content is not None:
        post.content = post_data.content
    if post_data.image_url is not None:
        post.image_url = post_data.image_url
    
    db.commit()
    db.refresh(post)
    
    post = db.query(Post).options(
        joinedload(Post.employee)
    ).filter(Post.id == post.id).first()
    
    return post


@router.delete("/posts/{post_id}")
async def delete_post(
    post_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """投稿を削除（論理削除）"""
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.employee_id == current_user.id
    ).first()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="投稿が見つかりません"
        )
    
    post.is_deleted = True
    db.commit()
    
    return {"message": "投稿を削除しました"}


# ===== Post Likes =====
@router.post("/posts/{post_id}/likes", response_model=PostLikeResponse)
async def toggle_post_like(
    post_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """投稿にいいね（トグル）"""
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.is_deleted == False
    ).first()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="投稿が見つかりません"
        )
    
    # 既にいいねしているかチェック
    existing_like = db.query(PostLike).filter(
        PostLike.post_id == post_id,
        PostLike.employee_id == current_user.id
    ).first()
    
    if existing_like:
        # いいねを削除
        db.delete(existing_like)
        post.likes_count = max(0, post.likes_count - 1)
        db.commit()
        return {"message": "いいねを解除しました"}
    else:
        # いいねを追加
        like = PostLike(
            post_id=post_id,
            employee_id=current_user.id
        )
        db.add(like)
        post.likes_count += 1
        db.commit()
        db.refresh(like)
        
        like = db.query(PostLike).options(
            joinedload(PostLike.employee)
        ).filter(PostLike.id == like.id).first()
        
        return like


@router.get("/posts/{post_id}/likes", response_model=List[PostLikeResponse])
async def get_post_likes(
    post_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """投稿のいいね一覧を取得"""
    likes = db.query(PostLike).options(
        joinedload(PostLike.employee)
    ).filter(
        PostLike.post_id == post_id
    ).order_by(PostLike.created_at.desc()).offset(skip).limit(limit).all()
    
    return likes


# ===== Comments =====
@router.post("/posts/{post_id}/comments", response_model=CommentResponse)
async def create_comment(
    post_id: UUID,
    comment_data: CommentCreate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """コメントを作成"""
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.is_deleted == False
    ).first()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="投稿が見つかりません"
        )
    
    comment = Comment(
        post_id=post_id,
        employee_id=current_user.id,
        content=comment_data.content
    )
    
    db.add(comment)
    post.comments_count += 1
    db.commit()
    db.refresh(comment)
    
    comment = db.query(Comment).options(
        joinedload(Comment.employee)
    ).filter(Comment.id == comment.id).first()
    
    return comment


@router.get("/posts/{post_id}/comments", response_model=List[CommentResponse])
async def get_comments(
    post_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """投稿のコメント一覧を取得"""
    comments = db.query(Comment).options(
        joinedload(Comment.employee)
    ).filter(
        Comment.post_id == post_id,
        Comment.is_deleted == False
    ).order_by(Comment.created_at.asc()).offset(skip).limit(limit).all()
    
    return comments


@router.put("/comments/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: UUID,
    comment_data: CommentUpdate,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """コメントを更新"""
    comment = db.query(Comment).filter(
        Comment.id == comment_id,
        Comment.employee_id == current_user.id,
        Comment.is_deleted == False
    ).first()
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="コメントが見つかりません"
        )
    
    comment.content = comment_data.content
    db.commit()
    db.refresh(comment)
    
    comment = db.query(Comment).options(
        joinedload(Comment.employee)
    ).filter(Comment.id == comment.id).first()
    
    return comment


@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """コメントを削除（論理削除）"""
    comment = db.query(Comment).filter(
        Comment.id == comment_id,
        Comment.employee_id == current_user.id
    ).first()
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="コメントが見つかりません"
        )
    
    comment.is_deleted = True
    post = db.query(Post).filter(Post.id == comment.post_id).first()
    if post:
        post.comments_count = max(0, post.comments_count - 1)
    
    db.commit()
    
    return {"message": "コメントを削除しました"}


# ===== Follows =====
@router.post("/follow/{following_id}", response_model=FollowResponse)
async def follow_user(
    following_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ユーザーをフォロー"""
    if following_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="自分自身をフォローすることはできません"
        )
    
    # 既にフォローしているかチェック
    existing_follow = db.query(Follow).filter(
        Follow.follower_id == current_user.id,
        Follow.following_id == following_id
    ).first()
    
    if existing_follow:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="既にフォローしています"
        )
    
    follow = Follow(
        follower_id=current_user.id,
        following_id=following_id
    )
    
    db.add(follow)
    db.commit()
    db.refresh(follow)
    
    follow = db.query(Follow).options(
        joinedload(Follow.follower),
        joinedload(Follow.following)
    ).filter(Follow.id == follow.id).first()
    
    return follow


@router.delete("/follow/{following_id}")
async def unfollow_user(
    following_id: UUID,
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ユーザーのフォローを解除"""
    follow = db.query(Follow).filter(
        Follow.follower_id == current_user.id,
        Follow.following_id == following_id
    ).first()
    
    if not follow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="フォローしていません"
        )
    
    db.delete(follow)
    db.commit()
    
    return {"message": "フォローを解除しました"}


@router.get("/followers/{user_id}", response_model=List[EmployeeResponse])
async def get_followers(
    user_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """フォロワー一覧を取得"""
    followers = db.query(Employee).join(
        Follow, Employee.id == Follow.follower_id
    ).filter(
        Follow.following_id == user_id
    ).offset(skip).limit(limit).all()
    
    return followers


@router.get("/following/{user_id}", response_model=List[EmployeeResponse])
async def get_following(
    user_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """フォロー中一覧を取得"""
    following = db.query(Employee).join(
        Follow, Employee.id == Follow.following_id
    ).filter(
        Follow.follower_id == user_id
    ).offset(skip).limit(limit).all()
    
    return following


@router.get("/users/{user_id}/profile", response_model=EmployeeResponse)
async def get_user_profile(
    user_id: UUID,
    db: Session = Depends(get_db)
):
    """ユーザープロフィールを取得"""
    user = db.query(Employee).filter(Employee.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ユーザーが見つかりません"
        )
    
    return user

