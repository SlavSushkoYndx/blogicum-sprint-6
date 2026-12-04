"""Forms for editing profile information, posts, and comments."""

from django.contrib.auth import get_user_model
from django import forms

from .models import Comment, Post


class ProfileForm(forms.ModelForm):
    """Edit a user's public profile and contact address."""

    class Meta:
        model = get_user_model()
        fields = ('first_name', 'last_name', 'username', 'email')


class PostForm(forms.ModelForm):
    """Create or edit a post without allowing author or status changes."""

    class Meta:
        model = Post
        fields = ('title', 'text', 'pub_date', 'location', 'category', 'image')
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
        }


class CommentForm(forms.ModelForm):
    """Enter the text of one comment."""

    class Meta:
        model = Comment
        fields = ('text',)
