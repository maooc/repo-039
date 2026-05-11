import os
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = '创建测试用户、模板和商品数据'

    def handle(self, *args, **options):
        from core.models import ImportTemplate, Product
        
        test_username = os.environ.get('TEST_USERNAME', 'testuser')
        test_password = os.environ.get('TEST_PASSWORD', 'testpass123')
        test_email = os.environ.get('TEST_EMAIL', 'testuser@example.com')
        
        user, created = User.objects.get_or_create(
            username=test_username,
            defaults={
                'email': test_email,
                'is_staff': True,
                'is_superuser': True,
            }
        )
        
        if created:
            user.set_password(test_password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f'[用户] 创建测试用户: {test_username} / {test_password}'))
        else:
            self.stdout.write(self.style.WARNING(f'[用户] 测试用户已存在: {test_username}'))
        
        template, created = ImportTemplate.objects.get_or_create(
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
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'[模板] 创建导入模板: ID={template.id}'))
        else:
            self.stdout.write(self.style.WARNING(f'[模板] 导入模板已存在: ID={template.id}'))
        
        products = [
            {'sku': 'SKU001', 'name': '苹果 MacBook Pro 14寸', 'price': Decimal('14999.00')},
            {'sku': 'SKU002', 'name': '苹果 iPhone 15 Pro', 'price': Decimal('7999.00')},
            {'sku': 'SKU003', 'name': '苹果 AirPods Pro', 'price': Decimal('1899.00')},
            {'sku': 'SKU004', 'name': '苹果 iPad Air', 'price': Decimal('4599.00')},
            {'sku': 'SKU005', 'name': '苹果 Watch Series 9', 'price': Decimal('2999.00')},
        ]
        
        for product_data in products:
            product, created = Product.objects.get_or_create(
                sku=product_data['sku'],
                defaults={
                    'name': product_data['name'],
                    'price': product_data['price'],
                    'is_active': True,
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'[商品] 创建: {product.sku} - {product.name} - ¥{product.price}'))
            else:
                self.stdout.write(self.style.WARNING(f'[商品] 已存在: {product.sku} - {product.name}'))
        
        self.stdout.write(self.style.SUCCESS('\n=========================================='))
        self.stdout.write(self.style.SUCCESS('所有种子数据初始化完成！'))
        self.stdout.write(self.style.SUCCESS('=========================================='))
        self.stdout.write(f'测试账号: {test_username} / {test_password}')
        self.stdout.write(f'模板 ID: {template.id}')
        self.stdout.write(f'商品数量: {Product.objects.filter(is_active=True).count()}')
