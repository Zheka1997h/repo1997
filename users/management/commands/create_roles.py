#####
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group


class Command(BaseCommand):
    help = 'Создаёт группы Пользователь и Менеджер'

    def handle(self, *args, **kwargs):
        Group.objects.get_or_create(name='Пользователь')
        Group.objects.get_or_create(name='Менеджер')
        self.stdout.write(self.style.SUCCESS('✅ Роли созданы!'))