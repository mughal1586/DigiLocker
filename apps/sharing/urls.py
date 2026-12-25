from django.urls import path
from . import views

app_name = 'sharing'

urlpatterns = [
    path('', views.index, name='index'),
    path('create/', views.create, name='create'),
    path('<int:pk>/revoke/', views.revoke, name='revoke'),
    path('<int:pk>/permission/', views.update_permission, name='update_permission'),
]
