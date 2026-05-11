from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import (
    User,
    ImportTemplate,
    ImportBatch,
    ImportRow,
    Product,
    AuditLog
)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        username = data.get('username')
        password = data.get('password')

        if username and password:
            user = authenticate(username=username, password=password)
            if user:
                if not user.is_active:
                    raise serializers.ValidationError('用户已被禁用')
                data['user'] = user
            else:
                raise serializers.ValidationError('用户名或密码错误')
        else:
            raise serializers.ValidationError('必须提供用户名和密码')
        return data


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class ImportTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportTemplate
        fields = ['id', 'name', 'description', 'columns', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class ImportBatchSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    template_name = serializers.CharField(source='template.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ImportBatch
        fields = [
            'id', 'user', 'template', 'template_name', 'file_name', 
            'file_hash', 'status', 'status_display', 'total_rows', 
            'error_rows', 'success_rows', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'file_hash', 'status', 'created_at', 'updated_at']


class ImportRowSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    error_type_display = serializers.CharField(source='get_error_type_display', read_only=True)

    class Meta:
        model = ImportRow
        fields = [
            'id', 'batch', 'row_number', 'raw_data', 'fixed_data', 
            'sku', 'price', 'status', 'status_display', 
            'error_type', 'error_type_display', 'error_message', 
            'error_column', 'suggestion', 'created_at', 'updated_at'
        ]
        read_only_fields = ['batch', 'row_number', 'raw_data', 'created_at', 'updated_at']


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'sku', 'name', 'price', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class AuditLogSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            'id', 'user', 'batch', 'row', 'action', 'action_display', 
            'details', 'ip_address', 'created_at'
        ]
        read_only_fields = ['user', 'batch', 'row', 'action', 'details', 'ip_address', 'created_at']


class FixErrorRowSerializer(serializers.Serializer):
    sku = serializers.CharField(required=False)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)

    def validate(self, data):
        if not data:
            raise serializers.ValidationError('至少需要提供一个修复字段')
        return data


class UploadCsvSerializer(serializers.Serializer):
    file = serializers.FileField()
    template_id = serializers.IntegerField()

    def validate_file(self, value):
        if not value.name.endswith('.csv'):
            raise serializers.ValidationError('只支持 CSV 文件')
        return value
