from django.urls import path
from . import views

app_name = 'temporary_access'

urlpatterns = [
    path('', views.index, name='index'),
    path('create/', views.create, name='create'),
    path('<int:pk>/revoke/', views.revoke, name='revoke'),
]
