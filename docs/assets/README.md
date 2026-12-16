# 截图

这些截图是从本地运行的实例上用无头 Chrome 自动抓的（Mock 模式，演示账号数据），
所以和 `docker compose up` 后看到的样子一致。

| 文件 | 页面 |
| --- | --- |
| `home.png` | 首页：定位、三步流程、最近分析 |
| `jobs.png` | 岗位库：示例 JD 列表与搜索 |
| `analysis.png` | 匹配报告：分数环、五维雷达、缺口清单、学习计划入口 |
| `plan.png` | 学习计划：分阶段任务表、里程碑、导出 |
| `api-docs.png` | FastAPI 自动生成的 OpenAPI 文档 |
| `live-usage.png` | **真实百炼调用**下的「模型用量」页：`mock=0`、真实 `request_id`、token 数 |
| `live-analysis.png` | **真实调用**产出的匹配报告（思考链关闭，单次约 18s） |

## 自己重新截图

```powershell
# 1. 起后端（默认 Mock 模式，自带演示账号与种子岗位）
cd backend
$env:MOCK_LLM = "1"
python -m uvicorn app.main:app --port 8012

# 2. 构建前端，让后端单端口托管
cd ../frontend && pnpm build

# 3. 无头模式抓图（Windows Chrome 路径）
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
& $chrome --headless=new --disable-gpu --hide-scrollbars --window-size=1440,1000 `
  --virtual-time-budget=12000 --screenshot=..\docs\assets\home.png `
  "http://127.0.0.1:8012/login?demo=1&next=/"
```

`/login?demo=1&next=<路径>` 是内置的演示直达链接：自动用演示账号登录并跳到目标页，方便评审一次性看到全部页面。

> 注意：截图里不含任何真实简历或个人信息，示例简历在 `samples/` 下且为虚构内容。