from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User,
    ImportTemplate,
    ImportBatch,
    ImportRow,
    Product,
    AuditLog
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    search_fields = ('username', 'email')


@admin.register(ImportTemplate)
class ImportTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = ('file_name', 'user', 'status', 'total_rows', 'error_rows', 'success_rows', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('file_name', 'file_hash')
    readonly_fields = ('file_hash', 'created_at', 'updated_at')


@admin.register(ImportRow)
class ImportRowAdmin(admin.ModelAdmin):
    list_display = ('batch', 'row_number', 'sku', 'price', 'status', 'error_type')
    list_filter = ('status', 'error_type')
    search_fields = ('sku',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name', 'price', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('sku', 'name')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'batch', 'ip_address', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('user__username',)
    readonly_fields = ('created_at',)
