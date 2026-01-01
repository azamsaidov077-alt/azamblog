# articles/urls.py
from django.urls import path
from .views import (
    ArticleListView,
    ArticleDetailView,
    ArticleUpdateView,
    ArticleDeleteView,
    ArticleCreateView,
    add_comment,
    edit_comment,
    delete_comment,
    search_articles,
    my_articles,
    AuthorArticlesView,
    get_comments,
    toggle_article_like,
)

urlpatterns = [
    # Asosiy maqola URL'lari
    path('', ArticleListView.as_view(), name='article_list'),
    path('<int:pk>/', ArticleDetailView.as_view(), name='article_detail'),
    path('<int:pk>/edit/', ArticleUpdateView.as_view(), name='article_update'),
    path('<int:pk>/delete/', ArticleDeleteView.as_view(), name='article_delete'),
    path('new/', ArticleCreateView.as_view(), name='article_create'),

    # Izoh URL'lari
    path('<int:pk>/comment/', add_comment, name='add_comment'),
    path('comment/<int:pk>/edit/', edit_comment, name='edit_comment'),
    path('comment/<int:pk>/delete/', delete_comment, name='delete_comment'),
    path('<int:pk>/comments/', get_comments, name='get_comments'),

    # Qo'shimcha URL'lar
    path('search/', search_articles, name='search_articles'),
    path('my-articles/', my_articles, name='my_articles'),
    path('author/<int:author_id>/', AuthorArticlesView.as_view(), name='author_articles'),

    # Like/Dislike
    path('<int:pk>/like/', toggle_article_like, name='toggle_like'),
]