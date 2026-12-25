from .models import Notification
from .services import send_due_expiry_reminders


def notifications(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {'unread_notifications_count': 0}
    send_due_expiry_reminders(user)
    count = Notification.objects.filter(user=user, is_read=False).count()
    return {'unread_notifications_count': count}
