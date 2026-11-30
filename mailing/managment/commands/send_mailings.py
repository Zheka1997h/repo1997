#####
from django.core.management.base import BaseCommand
from django.utils import timezone
from mailing.models import Mailing
from mailing.services import send_mailing


class Command(BaseCommand):
    help = 'Отправляет все рассылки, для которых сейчас разрешена отправка'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        mailings = Mailing.objects.filter(
            is_active=True,
            start_time__lte=now,
            end_time__gte=now,
        )

        if not mailings.exists():
            self.stdout.write(self.style.WARNING('Нет рассылок для отправки.'))
            return

        self.stdout.write(f'Найдено рассылок: {mailings.count()}')

        for mailing in mailings:
            self.stdout.write(f'\nОтправляю: {mailing}')
            try:
                result = send_mailing(mailing)
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ Успешно: {result["success"]}, Ошибок: {result["failed"]}'
                ))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ✗ Ошибка: {e}'))

        self.stdout.write(self.style.SUCCESS('\nГотово!'))