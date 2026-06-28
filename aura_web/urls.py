from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_photo_view, name='upload_photo'),
    path('dashboard/<uuid:pk>/', views.processing_dashboard_view, name='processing_dashboard'),
    path('api/status/<uuid:pk>/', views.check_edit_status_api, name='check_edit_status'),
]