#!/bin/bash

set -e

echo "=========================================="
echo "Django 导入工作台 - 本地开发启动脚本"
echo "=========================================="
echo ""
echo "提示: 如果使用 Docker，建议直接运行: docker compose up -d --build"
echo "      Docker 方式会自动完成所有初始化步骤。"
echo ""
echo "本脚本用于本地开发环境（非 Docker）..."
echo ""

echo "[1/4] 检查目录结构..."
mkdir -p uploads staticfiles media

echo ""
echo "[2/4] 安装 Python 依赖..."
pip install -r requirements.txt

echo ""
echo "[3/4] 运行数据库迁移..."
python manage.py makemigrations --no-input
python manage.py migrate --no-input

echo ""
echo "[4/4] 创建测试数据..."
python manage.py init_seed

echo ""
echo "=========================================="
echo "本地环境初始化完成！"
echo "=========================================="
echo ""
echo "测试账号:"
echo "  用户名: testuser"
echo "  密码: testpass123"
echo ""
echo "运行命令启动服务:"
echo "  python manage.py runserver"
echo ""
echo "访问地址:"
echo "  API 服务: http://localhost:8000/"
echo "  Swagger 文档: http://localhost:8000/swagger/"
echo "  ReDoc 文档: http://localhost:8000/redoc/"
echo "  Admin 后台: http://localhost:8000/admin/"
echo ""
