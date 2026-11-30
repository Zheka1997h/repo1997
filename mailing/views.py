from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View , TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings

from .models import Client, Message, Mailing, Attempt
from .forms import ClientForm, MessageForm, MailingForm
from .services import send_mailing


# ===== ГЛАВНАЯ =====

class HomeView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = 'mailing/home.html'
    context_object_name = 'recent_mailings'

    def get_queryset(self):
        user = self.request.user
        if user.is_manager:
            return Mailing.objects.all()[:5]
        return Mailing.objects.filter(owner=user)[:5]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cache_key = f'home_stats_{self.request.user.pk}'
        stats = cache.get(cache_key)

        if stats is None:
            now = timezone.now()
            user = self.request.user
            if user.is_manager:
                mailings_qs = Mailing.objects.all()
                clients_count = Client.objects.count()
            else:
                mailings_qs = Mailing.objects.filter(owner=user)
                clients_count = Client.objects.filter(owner=user).count()

            stats = {
                'total_mailings': mailings_qs.count(),
                'active_mailings': mailings_qs.filter(
                    start_time__lte=now, end_time__gte=now, is_active=True
                ).count(),
                'total_clients': clients_count,
            }
            cache.set(cache_key, stats, timeout=settings.CACHE_TTL['home_stats'])

        context['stats'] = stats
        return context


# ===== КЛИЕНТЫ =====

class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'mailing/client_list.html'
    context_object_name = 'clients'
    paginate_by = 10

    def get_queryset(self):
        if self.request.user.is_manager:
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class ClientDetailView(LoginRequiredMixin, DetailView):
    model = Client
    template_name = 'mailing/client_detail.html'
    context_object_name = 'client'


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailing/client_form.html'
    success_url = reverse_lazy('mailing:client_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        cache.delete(f'home_stats_{self.request.user.pk}')
        return response


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailing/client_form.html'
    success_url = reverse_lazy('mailing:client_list')


class ClientDeleteView(LoginRequiredMixin, DeleteView):
    model = Client
    template_name = 'mailing/client_confirm_delete.html'
    success_url = reverse_lazy('mailing:client_list')


# ===== СООБЩЕНИЯ =====

class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = 'mailing/message_list.html'
    context_object_name = 'messages'
    paginate_by = 10


class MessageDetailView(LoginRequiredMixin, DetailView):
    model = Message
    template_name = 'mailing/message_detail.html'
    context_object_name = 'message'


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailing/message_form.html'
    success_url = reverse_lazy('mailing:message_list')


class MessageUpdateView(LoginRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailing/message_form.html'
    success_url = reverse_lazy('mailing:message_list')


class MessageDeleteView(LoginRequiredMixin, DeleteView):
    model = Message
    template_name = 'mailing/message_confirm_delete.html'
    success_url = reverse_lazy('mailing:message_list')


# ===== РАССЫЛКИ =====

class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = 'mailing/mailing_list.html'
    context_object_name = 'mailings'
    paginate_by = 10

    def get_queryset(self):
        if self.request.user.is_manager:
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=self.request.user)


class MailingDetailView(LoginRequiredMixin, DetailView):
    model = Mailing
    template_name = 'mailing/mailing_detail.html'
    context_object_name = 'mailing'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['attempts'] = self.object.attempts.all()[:20]
        return context


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailing/mailing_form.html'
    success_url = reverse_lazy('mailing:mailing_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        cache.delete(f'home_stats_{self.request.user.pk}')
        return response


class MailingUpdateView(LoginRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailing/mailing_form.html'
    success_url = reverse_lazy('mailing:mailing_list')


class MailingDeleteView(LoginRequiredMixin, DeleteView):
    model = Mailing
    template_name = 'mailing/mailing_confirm_delete.html'
    success_url = reverse_lazy('mailing:mailing_list')


class MailingSendView(LoginRequiredMixin, View):
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        if mailing.owner != request.user and not request.user.is_manager:
            messages.error(request, 'Нет прав для запуска рассылки.')
            return redirect('mailing:mailing_detail', pk=mailing.pk)

        try:
            result = send_mailing(mailing)
            messages.success(
                request,
                f'Отправлено! Успешно: {result["success"]}, Ошибок: {result["failed"]}'
            )
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')

        return redirect('mailing:mailing_detail', pk=mailing.pk)


# ===== СТАТИСТИКА =====

class StatsView(LoginRequiredMixin, TemplateView):
    template_name = 'mailing/stats.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_manager:
            mailings = Mailing.objects.all()
        else:
            mailings = Mailing.objects.filter(owner=user)

        attempts = Attempt.objects.filter(mailing__in=mailings)
        total = attempts.count()
        success = attempts.filter(status=Attempt.STATUS_SUCCESS).count()
        failed = attempts.filter(status=Attempt.STATUS_FAILED).count()

        if total > 0:
            success_percent = round((success / total) * 100)
            failed_percent = 100 - success_percent
        else:
            success_percent = 0
            failed_percent = 0

        context['total_attempts'] = total
        context['success_attempts'] = success
        context['failed_attempts'] = failed
        context['success_percent'] = success_percent
        context['failed_percent'] = failed_percent
        return context

####3