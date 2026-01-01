from django.urls import path
from .views import HomePageView

urlpatterns = [
    path('', HomePageView.as_view(), name='home'),  # <-- Bu asosiy yo'l bo'lishi kerak
]