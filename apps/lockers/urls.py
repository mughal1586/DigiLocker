from django.urls import path
from . import views

app_name = 'lockers'

urlpatterns = [
    path('', views.index, name='index'),
    path('trash/', views.trash, name='trash'),
    path('create/', views.create, name='create'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/edit/', views.edit, name='edit'),
    path('<int:pk>/delete/', views.delete, name='delete'),
    path('<int:pk>/restore/', views.restore, name='restore'),
]
