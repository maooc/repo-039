# 数据导入任务与错误修复工作台 (MVP)

基于 Django 5 + DRF 的 B2B 批发平台商品价格导入后台 MVP 版本。

## 技术栈

- Python 3.12
- Django 5.0
- Django REST Framework 3.15
- PostgreSQL 15
- drf-yasg (OpenAPI 文档)

## 核心能力

1. **CSV 上传**：支持 CSV 格式的商品价格批量导入
2. **数据校验**：必填项、数字格式、SKU 存在性校验
3. **在线修复**：查看错误详情和修复建议，在线修复错误行
4. **重试导入**：修复后重试写入商品价格
5. **幂等保障**：同一用户重复上传同 hash 文件返回已有批次
6. **状态机**：uploaded -> validated -> has_errors -> imported / failed

## API 接口

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/auth/login/ | 登录 | 公开 |
| GET | /api/templates/{id}/ | 模板详情 | 需登录 |
| POST | /api/batches/upload/ | 上传 CSV | 需登录 |
| GET | /api/batches/ | 导入批次列表 | 需登录 |
| GET | /api/batches/{id}/ | 批次详情 | 需登录 |
| GET | /api/batches/{id}/rows/errors/ | 错误行列表 | 需登录 |
| POST | /api/batches/{id}/rows/{row_id}/fix/ | 修复错误行 | 需登录 |
| POST | /api/batches/{id}/retry/ | 重试导入 | 需登录 |
| GET | /api/products/ | 商品价格列表 | 需登录 |
| GET | /api/audit-logs/ | 审计日志列表 | 需登录 |

## 🚀 快速启动

镜像内会自动启动 PostgreSQL、执行 Django 迁移、写入种子数据，并把 `/app` 初始化为 Git 仓库。

```bash
docker build -t data-import-error-repair-workbench .
docker run -d -p 18039:8000 --name docker-question-039 data-import-error-repair-workbench
```

启动后等待约 10-15 秒初始化完成，可以用登录接口做 smoke test：

```bash
curl -X POST http://127.0.0.1:18039/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"testpass123"}' \
  -c cookies.txt
curl http://127.0.0.1:18039/api/templates/ -b cookies.txt
```

**访问地址：**
- API 服务: http://127.0.0.1:18039/
- Swagger 文档: http://127.0.0.1:18039/swagger/
- ReDoc 文档: http://127.0.0.1:18039/redoc/
- Admin 后台: http://127.0.0.1:18039/admin/

**停止服务：**
```bash
docker stop docker-question-039
docker rm docker-question-039
```

## 📋 预置数据

### 测试账号
| 用户名 | 密码 | 权限 |
|--------|------|------|
| testuser | testpass123 | 超级管理员 |

### 导入模板
| ID | 名称 | 列定义 |
|----|------|--------|
| 1 | 商品价格导入模板 | `sku` (必填, string), `price` (必填, decimal) |

### 商品数据
| SKU | 商品名称 | 初始价格 |
|-----|---------|---------|
| SKU001 | 苹果 MacBook Pro 14寸 | 14999.00 |
| SKU002 | 苹果 iPhone 15 Pro | 7999.00 |
| SKU003 | 苹果 AirPods Pro | 1899.00 |
| SKU004 | 苹果 iPad Air | 4599.00 |
| SKU005 | 苹果 Watch Series 9 | 2999.00 |

## ✅ 完整验收步骤

### 步骤 1：登录获取 Session Cookie

```bash
curl -X POST http://127.0.0.1:18039/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"testpass123"}' \
  -c cookies.txt
```

### 步骤 2：查看模板详情

```bash
curl http://127.0.0.1:18039/api/templates/1/ \
  -b cookies.txt
```

### 步骤 3：上传包含错误的 CSV 文件

```bash
curl -X POST http://127.0.0.1:18039/api/batches/upload/ \
  -b cookies.txt \
  -F "file=@examples/price_import_with_error.csv" \
  -F "template_id=1"
```

### 步骤 4：查看错误行列表

```bash
curl http://127.0.0.1:18039/api/batches/1/rows/errors/ \
  -b cookies.txt
```

### 步骤 5：修复错误行

```bash
curl -X POST http://127.0.0.1:18039/api/batches/1/rows/2/fix/ \
  -b cookies.txt \
  -H "Content-Type: application/json" \
  -d '{"price": 8999.00}'
```

### 步骤 6：重试导入

```bash
curl -X POST http://127.0.0.1:18039/api/batches/1/retry/ \
  -b cookies.txt
```

### 步骤 7：验证商品价格已更新

```bash
curl "http://127.0.0.1:18039/api/products/?search=SKU002" \
  -b cookies.txt
```

## 📊 校验规则

| 校验类型 | 错误代码 | 触发条件 |
|---------|---------|---------|
| 必填项缺失 | required | 字段为空或缺失 |
| 数字格式错误 | number_format | 价格字段非数字或负数 |
| SKU 不存在 | sku_not_exist | 数据库中找不到对应 SKU |

## 🔄 批次状态机

```
uploaded (已上传)
    ↓
 validated (已校验)  ──┐
    ↓                   │
 has_errors (存在错误)  │ 无错误时
    ↓                   │
  修复后重试 ──────────┘
    ↓
 imported (已导入) 或 failed (导入失败)
```

## 📁 项目结构

```
├── config/                    # Django 项目配置
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/                      # 核心应用
│   ├── models.py             # 数据模型
│   ├── views.py              # API 视图
│   ├── serializers.py        # 序列化器
│   ├── services.py           # 业务逻辑
│   ├── admin.py              # Admin 后台
│   └── management/commands/
│       └── init_seed.py      # 种子数据命令
├── examples/                  # 示例 CSV 文件
│   ├── price_import_valid.csv
│   └── price_import_with_error.csv
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-entrypoint.sh
├── manage.py
├── quickstart.sh
├── README.md
└── requirements.txt
```

## 📄 许可证

MIT License
