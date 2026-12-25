from django import forms
from .models import Locker


class LockerForm(forms.ModelForm):
    class Meta:
        model = Locker
        fields = ('name', 'description', 'category')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Keep a sensible default while allowing API-style posts that omit category.
        self.fields['category'].required = False

    def clean_category(self):
        return self.cleaned_data.get('category') or Locker.CATEGORY_PERSONAL
