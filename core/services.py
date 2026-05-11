import csv
import hashlib
import os
from decimal import Decimal, InvalidOperation
from django.conf import settings
from django.utils import timezone
from typing import List, Tuple, Dict, Any, Optional

from .models import (
    ImportBatch,
    ImportRow,
    Product,
    AuditLog,
    User,
    ImportTemplate
)


class ImportService:
    def __init__(self, user: User):
        self.user = user

    def calculate_file_hash(self, file_content: bytes) -> str:
        return hashlib.sha256(file_content).hexdigest()

    def save_uploaded_file(self, file, file_name: str) -> Tuple[str, str]:
        upload_dir = settings.UPLOAD_DIR
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)
        
        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        safe_name = os.path.basename(file_name).replace(' ', '_')
        saved_name = f'{timestamp}_{safe_name}'
        file_path = os.path.join(upload_dir, saved_name)
        
        with open(file_path, 'wb') as f:
            for chunk in file.chunks():
                f.write(chunk)
        
        return file_path, saved_name

    def find_existing_batch(self, file_hash: str) -> Optional[ImportBatch]:
        try:
            return ImportBatch.objects.get(user=self.user, file_hash=file_hash)
        except ImportBatch.DoesNotExist:
            return None

    def upload_csv(self, file, template: ImportTemplate) -> ImportBatch:
        file_content = file.read()
        file.seek(0)
        
        file_hash = self.calculate_file_hash(file_content)
        
        existing_batch = self.find_existing_batch(file_hash)
        if existing_batch:
            return existing_batch
        
        file_path, saved_name = self.save_uploaded_file(file, file.name)
        
        batch = ImportBatch.objects.create(
            user=self.user,
            template=template,
            file_name=file.name,
            file_path=file_path,
            file_hash=file_hash,
            status=ImportBatch.STATUS_UPLOADED
        )
        
        self.create_audit_log(
            batch=batch,
            action=AuditLog.ACTION_UPLOAD,
            details={'file_name': file.name, 'file_hash': file_hash}
        )
        
        return batch

    def parse_csv(self, file_path: str) -> List[Dict[str, Any]]:
        rows = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row_num, row_data in enumerate(reader, start=2):
                rows.append({
                    'row_number': row_num,
                    'raw_data': row_data,
                })
        return rows

    def validate_row(self, row_data: Dict[str, Any], columns: List[Dict[str, Any]]) -> Dict[str, Any]:
        errors = []
        fixed_data = {}
        
        for column in columns:
            col_name = column['name']
            col_type = column.get('type', 'string')
            is_required = column.get('required', False)
            
            value = row_data.get(col_name, '').strip()
            
            if is_required and not value:
                errors.append({
                    'type': ImportRow.ERROR_TYPE_REQUIRED,
                    'column': col_name,
                    'message': f'{col_name} 为必填项',
                    'suggestion': f'请填写 {col_name} 字段'
                })
                continue
            
            if value:
                if col_type == 'decimal' or col_type == 'number':
                    try:
                        value = Decimal(value)
                        if value < 0:
                            errors.append({
                                'type': ImportRow.ERROR_TYPE_NUMBER,
                                'column': col_name,
                                'message': f'{col_name} 不能为负数',
                                'suggestion': f'请将 {col_name} 改为非负数'
                            })
                        else:
                            fixed_data[col_name] = float(value)
                    except (InvalidOperation, ValueError):
                        errors.append({
                            'type': ImportRow.ERROR_TYPE_NUMBER,
                            'column': col_name,
                            'message': f'{col_name} 格式错误，需要数字格式',
                            'suggestion': f'请将 {col_name} 改为正确的数字格式，例如: 100.50'
                        })
                else:
                    fixed_data[col_name] = value
        
        if 'sku' in fixed_data:
            sku = fixed_data['sku']
            try:
                Product.objects.get(sku=sku)
            except Product.DoesNotExist:
                errors.append({
                    'type': ImportRow.ERROR_TYPE_SKU_NOT_EXIST,
                    'column': 'sku',
                    'message': f'SKU "{sku}" 不存在',
                    'suggestion': f'请检查 SKU 是否正确，或先创建该商品'
                })
        
        return {
            'fixed_data': fixed_data,
            'errors': errors
        }

    def validate_batch(self, batch: ImportBatch) -> Tuple[int, int]:
        rows = self.parse_csv(batch.file_path)
        columns = batch.template.columns
        
        error_count = 0
        total_count = 0
        
        for row_data in rows:
            total_count += 1
            
            validation_result = self.validate_row(row_data['raw_data'], columns)
            errors = validation_result['errors']
            fixed_data = validation_result['fixed_data']
            
            sku = fixed_data.get('sku', row_data['raw_data'].get('sku', ''))
            price = fixed_data.get('price')
            
            import_row = ImportRow(
                batch=batch,
                row_number=row_data['row_number'],
                raw_data=row_data['raw_data'],
                sku=sku,
                price=price if price else None,
            )
            
            if errors:
                error_count += 1
                error = errors[0]
                import_row.status = ImportRow.STATUS_ERROR
                import_row.error_type = error['type']
                import_row.error_message = error['message']
                import_row.error_column = error['column']
                import_row.suggestion = error['suggestion']
            else:
                import_row.status = ImportRow.STATUS_VALIDATED
                import_row.fixed_data = fixed_data
            
            import_row.save()
        
        batch.total_rows = total_count
        batch.error_rows = error_count
        batch.success_rows = total_count - error_count
        
        if error_count > 0:
            batch.status = ImportBatch.STATUS_HAS_ERRORS
        else:
            batch.status = ImportBatch.STATUS_VALIDATED
        
        batch.save()
        
        self.create_audit_log(
            batch=batch,
            action=AuditLog.ACTION_VALIDATE,
            details={
                'total_rows': total_count,
                'error_rows': error_count,
                'success_rows': total_count - error_count
            }
        )
        
        return total_count, error_count

    def fix_error_row(self, row: ImportRow, fix_data: Dict[str, Any]) -> ImportRow:
        if 'sku' in fix_data:
            row.sku = fix_data['sku']
        
        if 'price' in fix_data:
            row.price = fix_data['price']
        
        if not row.fixed_data:
            row.fixed_data = {}
        
        row.fixed_data.update(fix_data)
        row.status = ImportRow.STATUS_FIXED
        row.error_type = None
        row.error_message = None
        row.error_column = None
        row.suggestion = None
        row.save()
        
        self.create_audit_log(
            batch=row.batch,
            row=row,
            action=AuditLog.ACTION_FIX,
            details={'fix_data': fix_data}
        )
        
        return row

    def retry_import(self, batch: ImportBatch) -> Tuple[int, int]:
        fixed_rows = ImportRow.objects.filter(
            batch=batch,
            status__in=[ImportRow.STATUS_FIXED, ImportRow.STATUS_VALIDATED]
        )
        
        success_count = 0
        fail_count = 0
        
        for row in fixed_rows:
            if row.status == ImportRow.STATUS_FIXED:
                validation_result = self.validate_row(row.fixed_data, batch.template.columns)
                if validation_result['errors']:
                    fail_count += 1
                    error = validation_result['errors'][0]
                    row.status = ImportRow.STATUS_ERROR
                    row.error_type = error['type']
                    row.error_message = error['message']
                    row.error_column = error['column']
                    row.suggestion = error['suggestion']
                    row.save()
                    continue
            
            try:
                sku = row.fixed_data.get('sku') if row.fixed_data else row.sku
                price = row.fixed_data.get('price') if row.fixed_data else row.price
                
                product = Product.objects.get(sku=sku)
                product.price = price
                product.save()
                
                row.status = ImportRow.STATUS_IMPORTED
                row.save()
                success_count += 1
                
            except Exception as e:
                fail_count += 1
                row.status = ImportRow.STATUS_ERROR
                row.error_message = str(e)
                row.save()
        
        error_rows = ImportRow.objects.filter(
            batch=batch,
            status=ImportRow.STATUS_ERROR
        ).count()
        
        success_rows = ImportRow.objects.filter(
            batch=batch,
            status=ImportRow.STATUS_IMPORTED
        ).count()
        
        batch.error_rows = error_rows
        batch.success_rows = success_rows
        
        if error_rows > 0:
            batch.status = ImportBatch.STATUS_HAS_ERRORS
        else:
            batch.status = ImportBatch.STATUS_IMPORTED
        
        batch.save()
        
        self.create_audit_log(
            batch=batch,
            action=AuditLog.ACTION_RETRY,
            details={
                'success_count': success_count,
                'fail_count': fail_count
            }
        )
        
        return success_count, fail_count

    def create_audit_log(self, action: str, details: Dict[str, Any], 
                          batch: Optional[ImportBatch] = None, 
                          row: Optional[ImportRow] = None) -> AuditLog:
        return AuditLog.objects.create(
            user=self.user,
            batch=batch,
            row=row,
            action=action,
            details=details
        )
