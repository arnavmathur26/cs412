from functools import wraps

from django.shortcuts import redirect
from django.urls import reverse

from .models import User

SESSION_KEY = 'project_user_id'


def login_user(request, user):
    '''Record `user` as logged in for this app, in this session.'''
    request.session[SESSION_KEY] = user.pk


def logout_user(request):
    '''Clear this app's logged-in user from the session, if any.'''
    request.session.pop(SESSION_KEY, None)


def get_current_user(request):
    '''Return the logged-in User for this session, or None.'''
    user_id = request.session.get(SESSION_KEY)
    if user_id is None:
        return None
    return User.objects.filter(pk=user_id).first()


def login_required(view_func):
    '''Decorator for function-based views: redirect anonymous requests to login.'''

    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if get_current_user(request) is None:
            return redirect(f"{reverse('login')}?next={request.path}")
        return view_func(request, *args, **kwargs)

    return wrapped


class LoginRequiredMixin:
    '''Mixin for class-based views: redirect anonymous requests to login.'''

    def dispatch(self, request, *args, **kwargs):
        if get_current_user(request) is None:
            return redirect(f"{reverse('login')}?next={request.path}")
        return super().dispatch(request, *args, **kwargs)
