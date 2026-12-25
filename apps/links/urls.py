from django.urls import path
from . import views

app_name = 'links'

urlpatterns = [
    path('', views.index, name='index'),
    path('create/', views.create, name='create'),
    path('<int:pk>/revoke/', views.revoke, name='revoke'),
]
