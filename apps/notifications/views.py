from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import NotificationPreferenceForm
from .models import Notification
from .services import get_preferences, send_due_expiry_reminders


@login_required
def index(request):
    send_due_expiry_reminders(request.user)
    notifications = Notification.objects.filter(user=request.user)
    return render(request, 'notifications/index.html', {'notifications': notifications})


@login_required
@require_POST
def open_notification(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    link = notification.link
    if link and url_has_allowed_host_and_scheme(link, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(link)
    return redirect('notifications:index')


@login_required
@require_POST
def mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, 'All notifications marked as read.')
    return redirect('notifications:index')


@login_required
def preferences(request):
    prefs = get_preferences(request.user)
    if request.method == 'POST':
        form = NotificationPreferenceForm(request.POST, instance=prefs)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification preferences updated.')
            return redirect('notifications:preferences')
    else:
        form = NotificationPreferenceForm(instance=prefs)
    return render(request, 'notifications/preferences.html', {'form': form})
