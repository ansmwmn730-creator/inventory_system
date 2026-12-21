from django.contrib.auth import get_user_model, login
from django.contrib import messages
from django.shortcuts import redirect
from django.views.decorators.http import require_POST


User = get_user_model()


@require_POST
def demo_login(request):
    try:
        user = User.objects.get(
            username='demo',
            is_active=True
        )

        login(request, user)

        return redirect('dashboard')

    except User.DoesNotExist:
        messages.error(
            request,
            'Demo account is currently unavailable.'
        )
        return redirect('login')