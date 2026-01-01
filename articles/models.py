# articles/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
from ckeditor.fields import RichTextField
from django.utils import timezone


class Article(models.Model):
    title = models.CharField(max_length=200)
    summary = models.CharField(max_length=200, blank=True)
    body = RichTextField()
    photo = models.ImageField(upload_to='images/', blank=True)
    date = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    author = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('article_detail', args=[str(self.id)])

    def comment_count(self):
        return self.comments.count()


class Comment(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    text = models.TextField(max_length=1000, verbose_name="Izoh matni")
    created_date = models.DateTimeField(default=timezone.now)
    updated_date = models.DateTimeField(auto_now=True)
    active = models.BooleanField(default=True)  # Admin tomonidan o'chirish uchun

    class Meta:
        ordering = ['-created_date']  # Eng yangi izohlar birinchi

    def __str__(self):
        return f"Comment by {self.author.username} on {self.article.title}"

    def get_absolute_url(self):
        return reverse('article_detail', args=[str(self.article.id)])