from django import forms

from .models import NotificationPreference


class NotificationPreferenceForm(forms.ModelForm):
    class Meta:
        model = NotificationPreference
        fields = [
            'shares_enabled',
            'document_activity_enabled',
            'expiry_reminders_enabled',
            'login_alerts_enabled',
        ]
        labels = {
            'shares_enabled': 'Documents, lockers, and temporary access shared with me',
            'document_activity_enabled': 'Activity on my documents (downloads and views)',
            'expiry_reminders_enabled': 'Reminders before temporary access expires',
            'login_alerts_enabled': 'New device sign-in alerts',
        }
