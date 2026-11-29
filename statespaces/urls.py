from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path('', views.reservation_summary, name='home'),
    path('reserve/', views.reserve_view, name='reserve'),
    path('reservations/<int:pk>/', views.reservation_confirmation,
         name='reservation_confirmation'),
    path('reservations/<int:pk>/delete/', views.reservation_delete,
         name='reservation_delete'),
    path('register/', views.register_view, name='register'),
    path(
        'login/',
        LoginView.as_view(template_name='accounts/login.html', authentication_form=LoginForm),
        name='login',
    ),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
]
