from django.contrib.auth import get_user_model
from django.db import migrations
from django.utils import timezone
from decimal import Decimal

User = get_user_model()


def create_seed_data(apps, schema_editor):
    ImportTemplate = apps.get_model('core', 'ImportTemplate')
    Product = apps.get_model('core', 'Product')
    
    price_template, _ = ImportTemplate.objects.get_or_create(
        name='商品价格导入模板',
        defaults={
            'description': '用于批量更新商品价格的导入模板',
            'columns': [
                {'name': 'sku', 'type': 'string', 'required': True, 'description': '商品SKU编码'},
                {'name': 'price', 'type': 'decimal', 'required': True, 'description': '商品价格'},
            ],
            'is_active': True,
        }
    )
    
    products = [
        {'sku': 'SKU001', 'name': '苹果 MacBook Pro 14寸', 'price': Decimal('14999.00')},
        {'sku': 'SKU002', 'name': '苹果 iPhone 15 Pro', 'price': Decimal('7999.00')},
        {'sku': 'SKU003', 'name': '苹果 AirPods Pro', 'price': Decimal('1899.00')},
        {'sku': 'SKU004', 'name': '苹果 iPad Air', 'price': Decimal('4599.00')},
        {'sku': 'SKU005', 'name': '苹果 Watch Series 9', 'price': Decimal('2999.00')},
    ]
    
    for product_data in products:
        Product.objects.get_or_create(
            sku=product_data['sku'],
            defaults={
                'name': product_data['name'],
                'price': product_data['price'],
                'is_active': True,
            }
        )


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_seed_data),
    ]
