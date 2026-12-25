from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('lockers/', include('apps.lockers.urls')),
    path('documents/', include('apps.documents.urls')),
    path('sharing/', include('apps.sharing.urls')),
    path('temporary-access/', include('apps.temporary_access.urls')),
    path('contacts/', include('apps.contacts.urls')),
    path('links/', include('apps.links.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('audit/', include('apps.audit.urls')),
    path('s/', include('apps.links.public_urls')),
    path('', RedirectView.as_view(pattern_name='dashboard:index', permanent=False)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
