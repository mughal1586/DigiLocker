from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.index, name='index'),
    path('trash/', views.trash, name='trash'),
    path('upload/', views.upload, name='upload'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/preview/', views.preview, name='preview'),
    path('<int:pk>/download/', views.download, name='download'),
    path('<int:pk>/edit/', views.edit, name='edit'),
    path('<int:pk>/delete/', views.delete, name='delete'),
    path('<int:pk>/restore/', views.restore, name='restore'),
]
