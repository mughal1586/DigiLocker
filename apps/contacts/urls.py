from django.urls import path
from . import views

app_name = 'contacts'

urlpatterns = [
    path('', views.index, name='index'),
    path('friends/add/', views.add_friend, name='add_friend'),
    path('friends/<int:pk>/remove/', views.remove_friend, name='remove_friend'),
    path('groups/create/', views.group_create, name='group_create'),
    path('groups/<int:pk>/', views.group_detail, name='group_detail'),
    path('groups/<int:pk>/edit/', views.group_edit, name='group_edit'),
    path('groups/<int:pk>/delete/', views.group_delete, name='group_delete'),
    path('groups/<int:pk>/members/add/', views.member_add, name='member_add'),
    path('groups/<int:pk>/members/<int:membership_id>/remove/', views.member_remove, name='member_remove'),
    path('groups/<int:pk>/members/<int:membership_id>/role/', views.member_role, name='member_role'),
]
