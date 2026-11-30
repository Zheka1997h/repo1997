####3
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import Attempt


def send_mailing(mailing):
    if not mailing.is_send_allowed():
        raise ValueError(
            f'Отправка запрещена. '
            f'Диапазон: {mailing.start_time} — {mailing.end_time}.'
        )

    clients = mailing.recipients.all()
    if not clients.exists():
        raise ValueError('У рассылки нет получателей.')

    attempts_to_create = []
    for client in clients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[client.email],
                fail_silently=False,
            )
            attempts_to_create.append(Attempt(
                mailing=mailing,
                client=client,
                status=Attempt.STATUS_SUCCESS,
                server_response='Письмо успешно отправлено',
            ))
        except Exception as e:
            attempts_to_create.append(Attempt(
                mailing=mailing,
                client=client,
                status=Attempt.STATUS_FAILED,
                server_response=str(e),
            ))

    Attempt.objects.bulk_create(attempts_to_create)

    success_count = sum(1 for a in attempts_to_create if a.status == Attempt.STATUS_SUCCESS)
    return {
        'total': len(attempts_to_create),
        'success': success_count,
        'failed': len(attempts_to_create) - success_count,
    }