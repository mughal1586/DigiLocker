from django.urls import path
from . import views

app_name = 'lockers'

urlpatterns = [
    path('', views.index, name='index'),
]
