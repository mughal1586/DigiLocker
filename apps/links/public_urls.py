from django.urls import path
from . import views

app_name = 'public_links'

urlpatterns = [
    path('<str:token>/', views.public_link_view, name='public_link'),
    path('<str:token>/download/', views.public_link_download, name='public_download'),
]
