from functools import wraps
from django.shortcuts import render
from django.contrib.auth.decorators import login_required


def role_required(*allowed_roles):

    def decorator(view_func):

        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):

            user = request.user

            if user.is_superuser or user.role in allowed_roles:
                return view_func(request, *args, **kwargs)

            return render(
                request,
                'accounts/permission_denied.html',
                status=403
            )

        return wrapper

    return decorator