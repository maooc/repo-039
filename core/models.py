import hashlib
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = '用户'
    
    def __str__(self):
        return self.username


class ImportTemplate(models.Model):
    name = models.CharField('模板名称', max_length=100)
    description = models.TextField('描述', blank=True, default='')
    columns = models.JSONField('列定义', default=list)
    is_active = models.BooleanField('是否启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'import_templates'
        verbose_name = '导入模板'
        verbose_name_plural = '导入模板'
    
    def __str__(self):
        return self.name


class ImportBatch(models.Model):
    STATUS_UPLOADED = 'uploaded'
    STATUS_VALIDATED = 'validated'
    STATUS_HAS_ERRORS = 'has_errors'
    STATUS_IMPORTED = 'imported'
    STATUS_FAILED = 'failed'

    STATUS_CHOICES = [
        (STATUS_UPLOADED, '已上传'),
        (STATUS_VALIDATED, '已校验'),
        (STATUS_HAS_ERRORS, '存在错误'),
        (STATUS_IMPORTED, '已导入'),
        (STATUS_FAILED, '导入失败'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='batches', verbose_name='创建用户')
    template = models.ForeignKey(ImportTemplate, on_delete=models.PROTECT, related_name='batches', verbose_name='导入模板')
    file_name = models.CharField('文件名', max_length=255)
    file_path = models.CharField('文件路径', max_length=500)
    file_hash = models.CharField('文件哈希', max_length=64, db_index=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_UPLOADED)
    total_rows = models.IntegerField('总行数', default=0)
    error_rows = models.IntegerField('错误行数', default=0)
    success_rows = models.IntegerField('成功行数', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'import_batches'
        verbose_name = '导入批次'
        verbose_name_plural = '导入批次'
        unique_together = ['user', 'file_hash']
    
    def __str__(self):
        return f'{self.file_name} ({self.get_status_display()})'
    
    def calculate_file_hash(self, file_content: bytes) -> str:
        return hashlib.sha256(file_content).hexdigest()


class ImportRow(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_VALIDATED = 'validated'
    STATUS_ERROR = 'error'
    STATUS_IMPORTED = 'imported'
    STATUS_FIXED = 'fixed'

    STATUS_CHOICES = [
        (STATUS_PENDING, '待处理'),
        (STATUS_VALIDATED, '已校验'),
        (STATUS_ERROR, '存在错误'),
        (STATUS_IMPORTED, '已导入'),
        (STATUS_FIXED, '已修复'),
    ]

    ERROR_TYPE_REQUIRED = 'required'
    ERROR_TYPE_NUMBER = 'number_format'
    ERROR_TYPE_SKU_NOT_EXIST = 'sku_not_exist'

    ERROR_TYPE_CHOICES = [
        (ERROR_TYPE_REQUIRED, '必填项缺失'),
        (ERROR_TYPE_NUMBER, '数字格式错误'),
        (ERROR_TYPE_SKU_NOT_EXIST, 'SKU不存在'),
    ]

    batch = models.ForeignKey(ImportBatch, on_delete=models.CASCADE, related_name='rows', verbose_name='所属批次')
    row_number = models.IntegerField('行号')
    raw_data = models.JSONField('原始数据', default=dict)
    fixed_data = models.JSONField('修复后数据', default=dict, null=True, blank=True)
    sku = models.CharField('SKU', max_length=100, db_index=True)
    price = models.DecimalField('价格', max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    error_type = models.CharField('错误类型', max_length=30, choices=ERROR_TYPE_CHOICES, null=True, blank=True)
    error_message = models.TextField('错误信息', null=True, blank=True)
    error_column = models.CharField('错误列', max_length=50, null=True, blank=True)
    suggestion = models.TextField('修复建议', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'import_rows'
        verbose_name = '导入行'
        verbose_name_plural = '导入行'
    
    def __str__(self):
        return f'行 {self.row_number}: {self.sku}'


class Product(models.Model):
    sku = models.CharField('SKU', max_length=100, unique=True, db_index=True)
    name = models.CharField('商品名称', max_length=200)
    price = models.DecimalField('价格', max_digits=12, decimal_places=2, default=0)
    description = models.TextField('描述', blank=True, default='')
    is_active = models.BooleanField('是否上架', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'products'
        verbose_name = '商品'
        verbose_name_plural = '商品'
    
    def __str__(self):
        return f'{self.sku} - {self.name}'


class AuditLog(models.Model):
    ACTION_UPLOAD = 'upload'
    ACTION_VALIDATE = 'validate'
    ACTION_FIX = 'fix'
    ACTION_RETRY = 'retry'
    ACTION_IMPORT = 'import'

    ACTION_CHOICES = [
        (ACTION_UPLOAD, '上传文件'),
        (ACTION_VALIDATE, '校验数据'),
        (ACTION_FIX, '修复错误'),
        (ACTION_RETRY, '重试导入'),
        (ACTION_IMPORT, '导入完成'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='audit_logs', verbose_name='操作用户')
    batch = models.ForeignKey(ImportBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs', verbose_name='关联批次')
    row = models.ForeignKey(ImportRow, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs', verbose_name='关联行')
    action = models.CharField('操作类型', max_length=20, choices=ACTION_CHOICES)
    details = models.JSONField('操作详情', default=dict)
    ip_address = models.CharField('IP地址', max_length=50, null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'audit_logs'
        verbose_name = '审计日志'
        verbose_name_plural = '审计日志'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.get_action_display()} - {self.created_at}'
