from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.index, name='index'),
    path('upload/', views.upload, name='upload'),
    path('<int:pk>/download/', views.download, name='download'),
    path('<int:pk>/delete/', views.delete, name='delete'),
]
