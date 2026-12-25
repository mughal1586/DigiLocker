from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.UserLogoutView.as_view(), name='logout'),
    path('register/', views.register_view, name='register'),
    path('verify-email/<uidb64>/<token>/', views.verify_email_view, name='verify_email'),
    path('verify-email/resend/', views.resend_verification_view, name='resend_verification'),
    path('profile/', views.profile_view, name='profile'),
    path('password/change/', views.UserPasswordChangeView.as_view(), name='password_change'),
    path('password/change/done/', views.UserPasswordChangeDoneView.as_view(), name='password_change_done'),
    path('password/reset/', views.UserPasswordResetView.as_view(), name='password_reset'),
    path('password/reset/done/', views.UserPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('password/reset/<uidb64>/<token>/', views.UserPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password/reset/complete/', views.UserPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    path('mfa/setup/', views.mfa_setup_view, name='mfa_setup'),
    path('mfa/verify/', views.mfa_verify_view, name='mfa_verify'),
    path('mfa/disable/', views.mfa_disable_view, name='mfa_disable'),
    path('theme/', views.theme_preference_view, name='theme'),
    path('sessions/<str:session_key>/revoke/', views.revoke_session_view, name='revoke_session'),
    path('sessions/revoke-others/', views.revoke_other_sessions_view, name='revoke_other_sessions'),
    path('deactivate/', views.deactivate_account_view, name='deactivate'),
    path('delete/', views.delete_account_view, name='delete_account'),
]
