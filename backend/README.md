# SBTI 后端服务

本目录提供课程项目的后端与数据库层。服务使用 Python 标准库实现 HTTP API，使用 SQLite 保存测评结果和用户反馈。

## 启动

```bash
python backend/server.py
```

默认地址为：

```text
http://127.0.0.1:5050
```

如需修改端口：

```bash
$env:SBTI_PORT = "8080"
python backend/server.py
```

## 接口

- `GET /api/health`：服务状态
- `POST /api/results`：保存测评结果
- `GET /api/results?limit=20`：读取最近测评记录
- `GET /api/stats`：读取统计信息
- `POST /api/feedback`：保存反馈

数据库文件默认生成在 `backend/sbti.db`，该文件属于运行时数据，不提交到仓库。
