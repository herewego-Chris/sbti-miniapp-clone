# 微信小程序运行说明

## 已完成内容

- 小程序前端：完成测试、结果分析、结果海报、相册保存和微信分享。
- 后端服务：新增 `backend/server.py`，提供标准 JSON API。
- 持久化存储：使用 SQLite 保存测评结果，首页展示总记录数、热门类型和最近记录。
- 离线处理：后端不可用时结果会暂存在本机，首页或结果页可手动同步。

## 本地运行

1. 在项目根目录启动后端：

```bash
python backend/server.py
```

2. 打开微信开发者工具。
3. 导入目录：`D:/软开/sbti`。
4. 编译运行。

## 关键文件

- `miniprogram/pages/index/index.js`：页面状态、答题流程、结果保存、历史统计。
- `miniprogram/pages/index/index.wxml`：首页、测试页、结果页结构。
- `miniprogram/pages/index/index.wxss`：页面样式。
- `miniprogram/utils/api.js`：小程序到后端的请求封装。
- `miniprogram/utils/sbti-logic.js`：测评计算逻辑。
- `backend/server.py`：后端 API 和 SQLite 数据库逻辑。

## 后端地址

默认 API 地址写在 `miniprogram/utils/api.js`：

```js
const API_BASE_URL = 'http://127.0.0.1:5050';
```

如果使用真机预览，需要把地址改成电脑局域网 IP，并确保手机和电脑在同一网络中。
