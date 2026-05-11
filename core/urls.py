from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'templates', views.ImportTemplateViewSet, basename='template')
router.register(r'batches', views.ImportBatchViewSet, basename='batch')
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'audit-logs', views.AuditLogViewSet, basename='audit-log')

urlpatterns = [
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('auth/logout/', views.LogoutView.as_view(), name='logout'),
    path('auth/me/', views.CurrentUserView.as_view(), name='current-user'),
    
    path('batches/<int:batch_pk>/rows/', views.ImportRowViewSet.as_view({'get': 'list'}), name='batch-rows-list'),
    path('batches/<int:batch_pk>/rows/<int:pk>/', views.ImportRowViewSet.as_view({'get': 'retrieve'}), name='batch-rows-detail'),
    path('batches/<int:batch_pk>/rows/errors/', views.ImportRowViewSet.as_view({'get': 'error_rows'}), name='batch-rows-errors'),
    path('batches/<int:batch_pk>/rows/<int:pk>/fix/', views.ImportRowViewSet.as_view({'post': 'fix_error'}), name='batch-rows-fix'),
    
    path('', include(router.urls)),
]
