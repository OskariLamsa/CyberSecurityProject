from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'polls'
urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('submit_password/', views.submit_password, name='submit_password'),
    path('', views.index, name='index'),
    path('<int:question_id>/', views.detail, name='detail'),
    path('<int:question_id>/results/', views.results, name='results'),
    path('<int:question_id>/vote/', views.vote, name='vote'),
    path('change-password/', views.submit_password, name='change_password'),
    path('security_question/', views.security_question, name='security_question'),
    path('submit_security_question/', views.submit_security_question, name='submit_security_question'),
    path('recover_password/', views.recover_password, name='recover_password'),
    path('recover_password_submit/', views.recover_password_submit, name='recover_password_submit'),
    path('request_password_reset/', views.request_password_reset, name='request_password_reset'),
]
