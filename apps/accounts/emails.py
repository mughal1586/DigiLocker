from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

from .tokens import make_email_verification_token, uidb64_for


def send_verification_email(request, user):
    uidb64 = uidb64_for(user)
    token = make_email_verification_token(user)
    path = reverse('accounts:verify_email', kwargs={'uidb64': uidb64, 'token': token})
    url = request.build_absolute_uri(path)
    subject = 'Verify your DigiLocker email address'
    body = render_to_string('accounts/verify_email.txt', {
        'user': user,
        'verification_url': url,
        'timeout_hours': 24,
    })
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
