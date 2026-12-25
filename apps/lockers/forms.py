from django import forms
from .models import Locker


class LockerForm(forms.ModelForm):
    class Meta:
        model = Locker
        fields = ('name', 'description')
