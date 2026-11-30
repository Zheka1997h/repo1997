#####
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from .models import CustomUser
from .forms import CustomUserCreationForm, CustomAuthenticationForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('mailing:home')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            confirmation_link = request.build_absolute_uri(
                f'/users/confirm/{uid}/{token}/'
            )
            send_mail(
                subject='Подтверждение регистрации',
                message=f'Перейдите по ссылке: {confirmation_link}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            messages.success(request, 'Регистрация успешна! Проверьте почту.')
            return redirect('users:login')
    else:
        form = CustomUserCreationForm()

    return render(request, 'users/register.html', {'form': form})


def confirm_email_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_confirmed = True
        user.is_active = True
        user.save()
        messages.success(request, 'Email подтверждён! Теперь вы можете войти.')
        return redirect('users:login')
    else:
        messages.error(request, 'Ссылка недействительна.')
        return redirect('users:register')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('mailing:home')

    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_blocked:
                messages.error(request, 'Аккаунт заблокирован.')
                return redirect('users:login')
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}!')
            return redirect('mailing:home')
    else:
        form = CustomAuthenticationForm()

    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('users:login')