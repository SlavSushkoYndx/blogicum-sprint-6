"""Publication, profile, and comment views."""

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

PAGE_SIZE = 10


def posts_with_metadata():
    """Fetch the relations and counts used by post cards."""
    return Post.objects.select_related(
        'author', 'category', 'location'
    ).annotate(comment_count=Count('comments')).order_by('-pub_date', '-pk')


def public_posts():
    """Express the rules for visibility to the public."""
    return Q(
        is_published=True,
        category__is_published=True,
        pub_date__lte=timezone.now(),
    )


def page_of(request, posts):
    """Return one page of posts for the requested page number."""
    return Paginator(posts, PAGE_SIZE).get_page(request.GET.get('page'))


def readable_post(request, post_id):
    """Find a public post or a private post readable by its author."""
    allowed = public_posts()
    if request.user.is_authenticated:
        allowed |= Q(author=request.user)
    return get_object_or_404(posts_with_metadata().filter(allowed), pk=post_id)


def index(request):
    """List public posts on the front page."""
    return render(request, 'blog/index.html', {
        'page_obj': page_of(request, posts_with_metadata().filter(public_posts())),
    })


def profile(request, username):
    """Display the profile and posts visible to the visitor."""
    owner = get_object_or_404(get_user_model(), username=username)
    posts = posts_with_metadata().filter(author=owner)
    if request.user != owner:
        posts = posts.filter(public_posts())
    return render(request, 'blog/profile.html', {
        'profile': owner,
        'page_obj': page_of(request, posts),
    })


def category_posts(request, category_slug):
    """List public posts in one visible category."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    posts = posts_with_metadata().filter(public_posts(), category=category)
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page_of(request, posts),
    })


def detail_response(request, post, form):
    """Render a post and all its comments."""
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author').all(),
    })


def post_detail(request, post_id):
    """Display a post and its comment form."""
    return detail_response(request, readable_post(request, post_id), CommentForm())


@login_required
def edit_profile(request):
    """Allow a user to edit only their own profile."""
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        instance=request.user,
    )
    if request.method == 'POST' and form.is_valid():
        owner = form.save()
        return redirect('blog:profile', username=owner.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    """Create a post for the signed-in user."""
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
    )
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    """Allow the author to edit a post, including an unpublished one."""
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=post,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    """Show a confirmation, then delete a post owned by the user."""
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': PostForm(instance=post)})


@login_required
@require_POST
def add_comment(request, post_id):
    """Add a comment to a post the current user can read."""
    post = readable_post(request, post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return detail_response(request, post, form)


@login_required
def edit_comment(request, post_id, comment_id):
    """Allow only the comment author to edit it."""
    post = readable_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(
        request.POST if request.method == 'POST' else None,
        instance=comment,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment, 'form': form})


@login_required
def delete_comment(request, post_id, comment_id):
    """Confirm and delete a comment only for its author."""
    post = readable_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
