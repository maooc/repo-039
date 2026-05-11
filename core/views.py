from rest_framework import viewsets, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from django.db import transaction

from .models import (
    User,
    ImportTemplate,
    ImportBatch,
    ImportRow,
    Product,
    AuditLog
)
from .serializers import (
    LoginSerializer,
    UserSerializer,
    ImportTemplateSerializer,
    ImportBatchSerializer,
    ImportRowSerializer,
    ProductSerializer,
    AuditLogSerializer,
    FixErrorRowSerializer,
    UploadCsvSerializer
)
from .services import ImportService


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        
        from django.contrib.auth import login
        login(request, user)
        
        return Response({
            'message': '登录成功',
            'user': UserSerializer(user).data
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.contrib.auth import logout
        logout(request)
        return Response({'message': '登出成功'})


class ImportTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ImportTemplate.objects.filter(is_active=True)
    serializer_class = ImportTemplateSerializer
    permission_classes = [IsAuthenticated]


class ImportBatchViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ImportBatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ImportBatch.objects.filter(user=self.request.user).order_by('-created_at')

    @action(detail=False, methods=['post'], url_path='upload')
    def upload_csv(self, request):
        serializer = UploadCsvSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        file = serializer.validated_data['file']
        template_id = serializer.validated_data['template_id']
        
        try:
            template = ImportTemplate.objects.get(id=template_id, is_active=True)
        except ImportTemplate.DoesNotExist:
            return Response(
                {'error': '模板不存在或已禁用'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        service = ImportService(request.user)
        batch = service.upload_csv(file, template)
        
        is_new = batch.status == ImportBatch.STATUS_UPLOADED
        if is_new:
            service.validate_batch(batch)
            batch.refresh_from_db()
        
        return Response({
            'message': '文件上传成功' if is_new else '文件已存在，返回已有的批次',
            'is_new': is_new,
            'batch': ImportBatchSerializer(batch).data
        })

    @action(detail=True, methods=['post'], url_path='retry')
    def retry_import(self, request, pk=None):
        batch = self.get_object()
        
        if batch.status not in [ImportBatch.STATUS_HAS_ERRORS, ImportBatch.STATUS_FAILED]:
            return Response(
                {'error': '当前批次状态不支持重试'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        service = ImportService(request.user)
        success_count, fail_count = service.retry_import(batch)
        
        batch.refresh_from_db()
        return Response({
            'message': '重试导入完成',
            'success_count': success_count,
            'fail_count': fail_count,
            'batch': ImportBatchSerializer(batch).data
        })


class ImportRowViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ImportRowSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        batch_id = self.kwargs.get('batch_pk')
        queryset = ImportRow.objects.filter(batch__user=self.request.user)
        
        if batch_id:
            queryset = queryset.filter(batch_id=batch_id)
        
        return queryset.order_by('row_number')

    @action(detail=False, methods=['get'], url_path='errors')
    def error_rows(self, request, batch_pk=None):
        queryset = self.get_queryset().filter(status=ImportRow.STATUS_ERROR)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='fix')
    def fix_error(self, request, pk=None, batch_pk=None):
        row = self.get_object()
        
        if row.status != ImportRow.STATUS_ERROR:
            return Response(
                {'error': '该行没有错误需要修复'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = FixErrorRowSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        service = ImportService(request.user)
        fixed_row = service.fix_error_row(row, serializer.validated_data)
        
        return Response({
            'message': '修复成功',
            'row': ImportRowSerializer(fixed_row).data
        })


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True).order_by('-updated_at')
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return AuditLog.objects.filter(user=self.request.user).order_by('-created_at')


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
