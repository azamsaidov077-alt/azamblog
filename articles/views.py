# articles/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, UpdateView, DeleteView, CreateView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q
from .models import Article, Comment
from .forms import CommentForm, ArticleForm


class ArticleListView(ListView):
    model = Article
    template_name = 'article_list.html'
    context_object_name = 'articles'
    paginate_by = 9

    def get_queryset(self):
        queryset = Article.objects.all().order_by('-date')

        # "Mening maqolalarim" filtri
        if self.request.GET.get('my') and self.request.user.is_authenticated:
            queryset = queryset.filter(author=self.request.user)

        # Qidiruv funksiyasi
        search_query = self.request.GET.get('search', '')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(summary__icontains=search_query) |
                Q(body__icontains=search_query) |
                Q(author__username__icontains=search_query)
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Maqolalar soni
        context['total_articles'] = Article.objects.count()

        # Joriy foydalanuvchining maqolalari (agar kirgan bo'lsa)
        if self.request.user.is_authenticated:
            context['my_articles_count'] = Article.objects.filter(
                author=self.request.user
            ).count()

        # Qidiruv so'rovi
        context['search_query'] = self.request.GET.get('search', '')

        # Populyar maqolalar (eng ko'p izohga ega bo'lganlar)
        context['popular_articles'] = Article.objects.annotate(
            comment_count=Count('comments')
        ).order_by('-comment_count')[:5]

        return context


class ArticleDetailView(DetailView):
    model = Article
    template_name = 'article/article_detail.html'
    context_object_name = 'article'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Izohlar formasi
        context['comment_form'] = CommentForm()
        # Faqat faol izohlar
        context['comments'] = self.object.comments.filter(active=True)
        # Izohlar soni
        context['comments_count'] = self.object.comments.filter(active=True).count()

        # Tegishli maqolalar (bir xil muallifning boshqa maqolalari)
        context['related_articles'] = Article.objects.filter(
            author=self.object.author
        ).exclude(id=self.object.id)[:3]

        return context

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Ko'rishlar sonini oshirish (agar kerak bo'lsa)
        # obj.views += 1
        # obj.save(update_fields=['views'])
        return obj


class ArticleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Article
    form_class = ArticleForm  # form_class ni ishlatamiz
    template_name = 'article/article_update.html'

    def test_func(self):
        """Faqat muallif o'z maqolasini tahrirlashi mumkin"""
        article = self.get_object()
        return article.author == self.request.user

    def get_success_url(self):
        messages.success(self.request, "Maqola muvaffaqiyatli yangilandi!")
        return reverse_lazy('article_detail', kwargs={'pk': self.object.pk})

    def handle_no_permission(self):
        messages.error(self.request, "Siz faqat o'z maqolangizni tahrirlashingiz mumkin!")
        return redirect('article_detail', pk=self.get_object().pk)


class ArticleDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Article
    template_name = 'article/article_delete.html'
    success_url = reverse_lazy('article_list')

    def test_func(self):
        """Faqat muallif o'z maqolasini o'chirishi mumkin"""
        article = self.get_object()
        return article.author == self.request.user

    def delete(self, request, *args, **kwargs):
        messages.success(request, "Maqola muvaffaqiyatli o'chirildi!")
        return super().delete(request, *args, **kwargs)

    def handle_no_permission(self):
        messages.error(self.request, "Siz faqat o'z maqolangizni o'chirishingiz mumkin!")
        return redirect('article_detail', pk=self.get_object().pk)


class ArticleCreateView(LoginRequiredMixin, CreateView):
    model = Article
    form_class = ArticleForm  # form_class ni ishlatamiz
    template_name = 'article/article_new.html'

    def form_valid(self, form):
        # Avtomatik joriy foydalanuvchini muallif qilamiz
        form.instance.author = self.request.user
        messages.success(self.request, "Maqola muvaffaqiyatli yaratildi!")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('article_detail', kwargs={'pk': self.object.pk})


# ===================== COMMENT VIEWS =====================

@login_required
def add_comment(request, pk):
    """Yangi izoh qo'shish"""
    article = get_object_or_404(Article, pk=pk)

    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.article = article
            comment.author = request.user
            comment.save()

            messages.success(request, 'Izohingiz muvaffaqiyatli qo\'shildi!')

            # Agar AJAX so'rov bo'lsa
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'comment_id': comment.id,
                    'author': comment.author.username,
                    'author_id': comment.author.id,
                    'text': comment.text,
                    'created_date': comment.created_date.strftime('%d.%m.%Y %H:%M'),
                    'avatar_color': get_avatar_color(comment.author.username),
                })

            return redirect('article_detail', pk=article.pk)
        else:
            messages.error(request, 'Iltimos, izoh matnini to\'ldiring!')

    return redirect('article_detail', pk=article.pk)


@login_required
def edit_comment(request, pk):
    """Izohni tahrirlash"""
    comment = get_object_or_404(Comment, pk=pk)

    # Faqat izoh muallifi tahrirlashi mumkin
    if request.user != comment.author and not request.user.is_superuser:
        messages.error(request, 'Siz bu izohni tahrirlay olmaysiz!')
        return redirect('article_detail', pk=comment.article.pk)

    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Izoh muvaffaqiyatli tahrirlandi!')

            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'text': form.cleaned_data['text'],
                    'updated_date': timezone.now().strftime('%d.%m.%Y %H:%M'),
                })

        return redirect('article_detail', pk=comment.article.pk)

    # GET so'rovi uchun (modal form yoki alohida sahifa)
    return render(request, 'article/edit_comment.html', {
        'comment': comment,
        'form': CommentForm(instance=comment)
    })


@login_required
def delete_comment(request, pk):
    """Izohni o'chirish"""
    comment = get_object_or_404(Comment, pk=pk)
    article_pk = comment.article.pk

    # Faqat izoh muallifi yoki superuser o'chira oladi
    if request.user == comment.author or request.user.is_superuser:
        comment.delete()
        messages.success(request, 'Izoh muvaffaqiyatli o\'chirildi!')

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True})
    else:
        messages.error(request, 'Siz bu izohni o\'chira olmaysiz!')

    return redirect('article_detail', pk=article_pk)


# ===================== HELPER FUNCTIONS =====================

def get_avatar_color(username):
    """Foydalanuvchi nomiga qarab rang generatsiya qilish"""
    colors = [
        'bg-primary', 'bg-secondary', 'bg-success',
        'bg-danger', 'bg-warning', 'bg-info', 'bg-dark'
    ]
    # Username asosida rang tanlash
    index = sum(ord(char) for char in username) % len(colors)
    return colors[index]


# ===================== ADDITIONAL VIEWS =====================

def search_articles(request):
    """Kengaytirilgan qidiruv"""
    query = request.GET.get('q', '')

    if query:
        articles = Article.objects.filter(
            Q(title__icontains=query) |
            Q(summary__icontains=query) |
            Q(body__icontains=query) |
            Q(author__username__icontains=query)
        ).order_by('-date')
    else:
        articles = Article.objects.none()

    context = {
        'articles': articles,
        'query': query,
        'results_count': articles.count(),
        'page_title': f'"{query}" uchun qidiruv natijalari',
    }

    return render(request, 'article/search_results.html', context)


@login_required
def my_articles(request):
    """Foydalanuvchining barcha maqolalari"""
    articles = Article.objects.filter(
        author=request.user
    ).order_by('-date')

    context = {
        'articles': articles,
        'page_title': 'Mening maqolalarim',
        'my_articles_count': articles.count(),
    }

    return render(request, 'article/my_articles.html', context)


class AuthorArticlesView(ListView):
    """Muallifning barcha maqolalari"""
    model = Article
    template_name = 'article/author_articles.html'
    context_object_name = 'articles'
    paginate_by = 9

    def get_queryset(self):
        author_id = self.kwargs.get('author_id')
        return Article.objects.filter(
            author__id=author_id
        ).order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from django.contrib.auth import get_user_model
        User = get_user_model()

        author_id = self.kwargs.get('author_id')
        author = get_object_or_404(User, id=author_id)

        context['author'] = author
        context['page_title'] = f'{author.username} ning maqolalari'
        context['articles_count'] = self.get_queryset().count()

        return context


# ===================== API VIEWS (AJAX) =====================

def get_comments(request, pk):
    """AJAX orqali izohlarni olish"""
    article = get_object_or_404(Article, pk=pk)
    comments = article.comments.filter(active=True).order_by('-created_date')

    comments_data = []
    for comment in comments:
        comments_data.append({
            'id': comment.id,
            'author': comment.author.username,
            'author_id': comment.author.id,
            'text': comment.text,
            'created_date': comment.created_date.strftime('%d.%m.%Y %H:%M'),
            'updated_date': comment.updated_date.strftime('%d.%m.%Y %H:%M'),
            'is_author': comment.author == article.author,
            'is_current_user': comment.author == request.user,
            'avatar_color': get_avatar_color(comment.author.username),
        })

    return JsonResponse({
        'success': True,
        'comments': comments_data,
        'count': len(comments_data),
    })


@login_required
def toggle_article_like(request, pk):
    """Maqolani like/dislike qilish"""
    article = get_object_or_404(Article, pk=pk)

    # Bu yerda Like modelini yaratishingiz kerak
    # Hozircha demo uchun
    liked = False  # Database dan tekshirish kerak

    if liked:
        # Like ni olib tashlash
        messages.info(request, 'Like olib tashlandi')
        liked = False
    else:
        # Like qo'shish
        messages.success(request, 'Maqolani yoqtirdingiz!')
        liked = True

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'liked': liked,
            'likes_count': 0,  # Database dan olish kerak
        })

    return redirect('article_detail', pk=article.pk)