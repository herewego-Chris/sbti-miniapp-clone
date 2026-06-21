# SBTI 微信小程序课程项目

SBTI 是一个面向移动终端课程设计的微信小程序项目。项目包含微信小程序前端、Python 后端接口和 SQLite 数据库，用户完成 31 道题后可以生成性格类型、查看维度评分、保存结果、分享结果图，并在首页查看历史记录和统计数据。

## 功能概览

- 微信小程序测评流程：开始测试、逐题选择、进度提示、提交校验、结果页展示。
- 结果分析：输出主类型、匹配度、说明文案、十五维度评分和二级类型信息。
- 数据持久化：后端将测评结果写入 SQLite 数据库，小程序首页读取最近记录与类型统计。
- 离线暂存：后端不可用时，小程序先使用本地缓存保存记录，后端恢复后可同步。
- 结果分享：结果页支持生成结果海报、保存到相册和转发给朋友。
- 后端接口：提供健康检查、结果保存、结果查询、统计查询和反馈保存接口。

## 技术结构

```text
sbti/
├─ miniprogram/              # 微信小程序前端
│  ├─ pages/index/           # 主页面：测试、结果、历史统计
│  ├─ utils/api.js           # 后端 API 请求封装
│  ├─ utils/sbti-logic.js    # 测评计算逻辑
│  └─ utils/sbti-data.js     # 题目、类型、维度数据
├─ backend/
│  ├─ server.py              # Python HTTP API + SQLite
│  └─ README.md              # 后端接口说明
├─ project.config.json       # 微信开发者工具项目配置
└─ MINIPROGRAM_README.md     # 小程序运行说明
```

## 运行方式

1. 启动后端服务：

```bash
python backend/server.py
```

默认服务地址为 `http://127.0.0.1:5050`，数据库文件会自动生成在 `backend/sbti.db`。

2. 打开微信开发者工具，导入本项目根目录。

3. 编译运行小程序。`project.config.json` 已关闭本地开发阶段的 URL 校验，方便访问本地后端接口。

## 数据库表

- `results`：保存测评时间、昵称、结果类型、匹配度、维度评分、答题记录和客户端信息。
- `feedback`：保存用户反馈内容和联系方式。

运行时数据库文件不提交到仓库，已在 `.gitignore` 中排除。

## API 摘要

- `GET /api/health`：检查后端服务和数据库路径。
- `POST /api/results`：保存一次测评结果。
- `GET /api/results?limit=20`：读取最近测评结果。
- `GET /api/stats`：读取总记录数和高频类型统计。
- `POST /api/feedback`：保存反馈。

## 项目地址

GitHub：`https://github.com/herewego-Chris/sbti`

## 说明

本项目用于移动终端程序设计课程结课提交。测评文本和类型解释只用于娱乐和交互演示，不作为专业心理测评或医学诊断依据。
