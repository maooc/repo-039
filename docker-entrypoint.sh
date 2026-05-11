#!/bin/bash

set -e

echo "=========================================="
echo "Django 导入工作台 - 初始化脚本"
echo "=========================================="

DB_HOST=${DB_HOST:-127.0.0.1}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${DB_NAME:-import_workbench}
DB_USER=${DB_USER:-postgres}
DB_PASSWORD=${DB_PASSWORD:-import_password}

echo ""
echo "[1/6] 初始化 Git 仓库..."
if [ ! -d /app/.git ]; then
    git init
    git config user.email "docker@example.com"
    git config user.name "Docker Baseline"
fi

echo ""
echo "[2/6] 等待 PostgreSQL 数据库就绪 (60秒超时)..."
timeout=60
counter=0
until pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" 2>/dev/null; do
    counter=$((counter + 1))
    if [ $counter -ge $timeout ]; then
        echo "超时: PostgreSQL 未能在 $timeout 秒内启动"
        exit 1
    fi
    echo "等待 PostgreSQL 启动... ($counter/$timeout)"
    sleep 1
done
echo "PostgreSQL 已就绪"

echo ""
echo "[3/6] 配置数据库..."
if ! psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -t -c "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1; then
    echo "创建数据库: $DB_NAME"
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -c "CREATE DATABASE $DB_NAME"
else
    echo "数据库 $DB_NAME 已存在"
fi

echo ""
echo "[4/6] 创建数据库迁移文件..."
python manage.py makemigrations --no-input || true

echo ""
echo "[5/6] 运行数据库迁移..."
python manage.py migrate --no-input

echo ""
echo "[6/6] 创建种子数据和测试账号..."
python manage.py init_seed

echo ""
echo "收集静态文件..."
python manage.py collectstatic --no-input || true

echo ""
echo "=========================================="
echo "Django 初始化完成！"
echo "=========================================="
echo ""
echo "测试账号信息:"
echo "  用户名: testuser"
echo "  密码: testpass123"
echo ""
echo "访问地址:"
echo "  API 服务: http://localhost:8000/"
echo "  Swagger 文档: http://localhost:8000/swagger/"
echo "  ReDoc 文档: http://localhost:8000/redoc/"
echo "  Admin 后台: http://localhost:8000/admin/"
echo ""
echo "现在启动 Django 开发服务器..."
echo "=========================================="

exec "$@"
