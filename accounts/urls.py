from django.urls import path
from django.contrib.auth import views as auth_views

from .views import demo_login


urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='accounts/login.html',
            redirect_authenticated_user=True
        ),
        name='login'
    ),

    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),

    path(
        'demo-login/',
        demo_login,
        name='demo_login'
    ),
]