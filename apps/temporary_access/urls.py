from django.urls import path
from . import views

app_name = 'temporary_access'

urlpatterns = [
    path('', views.index, name='index'),
]
