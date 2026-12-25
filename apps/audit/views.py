from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import AuditEvent


@login_required
def index(request):
    events = AuditEvent.objects.filter(actor=request.user)[:100]
    return render(request, 'audit/index.html', {'events': events})
