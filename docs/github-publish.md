# 把 CreerLens 发布到 GitHub（逐条可照做）

> 目标：一个**公开仓库**，带 README、MIT 许可证、CI 绿标、截图、Release，
> 评审点开链接就能看懂、能跑起来。
>
> 下面命令里的 `<your-username>` 换成你的 GitHub 用户名，`<you@example.com>` 换成你注册 GitHub 用的邮箱。

---

## 0. 发布前自检（当前状态）

| 检查项 | 状态 | 说明 |
| --- | --- | --- |
| `README.md` | ✅ | 含定位、截图、架构、快速开始、百炼接入、配置表、API、伦理声明 |
| `README.en.md` | ✅ | 英文版，方便国际评审 |
| `LICENSE` | ✅ | MIT，GitHub 会自动识别为 MIT License |
| `.gitignore` | ✅ | 已排除 `.env` / `data/` / `node_modules/` / 本地依赖目录 |
| `.env` 未入库 | ✅ | 只有 `.env.example`（占位符，无真实 Key） |
| CI | ✅ | ruff + pytest + 前端构建 + Key 泄露扫描 |
| 截图 | ✅ | `docs/assets/*.png`，README 直接引用 |
| 社区文件 | ✅ | CONTRIBUTING / CODE_OF_CONDUCT / Issue & PR 模板 |
| 提交作者 | ⚠️ | 需要改成你自己的名字与邮箱（见第 1 步） |
| 远端仓库 | ❌ | 还没有 `origin`（见第 2–3 步） |

确认没有敏感文件被跟踪：

```bash
git ls-files | findstr /i ".env"      # Windows
git ls-files | grep -i "\.env"        # macOS / Linux
# 只应看到 .env.example
```

---

## 1. 修正提交身份（很重要）

当前 5 个 commit 的作者是占位身份 `CreerLens Dev <dev@creerlens.local>`，
推到 GitHub 后**不会关联到你的头像**，作业链接点进去像是"别人的仓库"。

```bash
# 1) 设置你的身份（写成你 GitHub 账号的邮箱，但用 noreply 邮箱也可以）
git config user.name  "Zhang San"
git config user.email "you@example.com"

# 2) 重写这 5 个 commit 的作者与提交者（还没 push，可以安全重写）
git rebase -r --root --exec "git commit --amend --no-edit --reset-author"

# 3) 确认
git log --format="%h %an <%ae>"
```

> 如果你的 GitHub 开启了「Email 隐私」，请用
> `12345678+<your-username>@users.noreply.github.com` 这种地址，
> 在 GitHub → Settings → Emails 里能找到自己的 noreply 邮箱。

**另一种做法**：不改历史，直接把仓库当成"初始化"，重新做一次干净的首次提交：

```bash
rm -rf .git
git init -b main
git add -A
git commit -m "chore: 初始化 CreerLens 开源项目"
```

（对课程作业来说，5 个语义化 commit 比 1 个巨提交更好看，建议优先用 rebase 方案。）

---

## 2. 在 GitHub 上创建仓库

1. 打开 <https://github.com/new>
2. 填写：
   - **Repository name**：`CreerLens`
   - **Description**：`用大模型做简历×岗位匹配，并生成可执行学习计划（阿里云百炼 / FastAPI / React）`
   - **Visibility**：`Public`（课程作业需要可访问；私有仓库外部评审打不开 Actions 日志）
3. **不要**勾选 "Add a README / .gitignore / license"——本地已经有了，勾了会产生冲突
4. 点 **Create repository**，页面会显示推送命令，先别关。

---

## 3. 关联远端并推送

### 方式 A：HTTPS + 个人访问令牌（最省事，Windows 推荐）

GitHub 从 2021 年起**不接受账号密码**，必须用 PAT（Personal Access Token）：

1. <https://github.com/settings/tokens> → **Generate new token (classic)**
2. 勾选 `repo` 权限，有效期选 30 天即可
3. 复制生成的 `ghp_...`（只显示一次）

```bash
git remote add origin https://github.com/<your-username>/CreerLens.git
git push -u origin main
# 提示输入用户名时填 your-username；密码处粘贴 PAT
```

> 想免输入：`git config --global credential.helper manager`（Windows 会弹窗并记住）。

### 方式 B：SSH（一次配置，长期省心）

```bash
ssh-keygen -t ed25519 -C "you@example.com"        # 一路回车
# 把 ~/.ssh/id_ed25519.pub 的内容贴到 https://github.com/settings/keys
git remote add origin git@github.com:<your-username>/CreerLens.git
git push -u origin main
```

推送成功的标志：终端显示 `main -> main`，打开仓库能看到 84 个文件、README 渲染出截图。

---

## 4. 仓库门面（评审第一眼看到的东西）

在仓库首页右侧点 ⚙️ **About**：

- **Description**：`简历 × 岗位智能匹配 + 学习计划生成 · 阿里云百炼 (Qwen) · FastAPI + React`
- **Website**：如果你后面部署了在线 Demo，填上去；没有就留空
- **Topics**（至少填 6 个）：
  `llm` `qwen` `dashscope` `alibaba-cloud` `resume-parser` `career` `fastapi` `react` `open-source` `study-plan`

再检查一遍：

- [ ] README 顶部 CI badge 是**绿色 passing**（点 Actions 看首次运行结果）
- [ ] 截图能正常显示（Markdown 里是相对路径 `docs/assets/home.png`）
- [ ] 右侧显示 `MIT license`
- [ ] 语言占比里 Python / TypeScript 都在（GitHub 按行数统计）

---

## 5. 打第一个 Release（有仪式感，也方便答辩引用）

```bash
git tag -a v0.1.0 -m "CreerLens v0.1.0：简历匹配 + 学习计划生成 MVP"
git push origin v0.1.0
```

然后在 GitHub → **Releases** → **Draft a new release**：

- Tag：`v0.1.0`
- Title：`v0.1.0 · MVP`
- 描述：把 `CHANGELOG.md` 里 `[0.1.0]` 那段贴进去
- 点 **Publish release**

---

## 6. 可选但加分

| 项 | 怎么做 |
| --- | --- |
| 保护 main | Settings → Branches → Add branch protection rule，勾 "Require status checks"（CI 通过才能合并） |
| 协作痕迹 | 从 `dev` 分支开一个 PR 再合并——即使一个人开发，也能体现 PR 流程 |
| 在线 Demo | 阿里云 ECS/函数计算部署 `docker compose`，把地址填进 About 的 Website |
| 社交预览图 | Settings → Social preview 上传 `docs/assets/home.png`，分享链接更专业 |

---

## 7. 常见报错对照表

| 现象 | 原因 | 解决 |
| --- | --- | --- |
| `remote: Support for password authentication was removed` | 用了账号密码 | 换 PAT 或 SSH（第 3 步） |
| `failed to push some refs ... fetch first` | 远端已有提交（建仓库时勾了 README） | `git pull --rebase origin main` 再推 |
| `! [rejected] main -> main (non-fast-forward)` | 同上 | 同上 |
| Actions 里 frontend job 失败 | pnpm 版本与 lockfile 不匹配 | 本仓库 CI 已固定 `pnpm 10`，若仍失败改成 `pnpm install --no-frozen-lockfile` |
| 截图在 GitHub 上裂开 | 图片没提交（被 gitignore 或大小写不一致） | `git ls-files docs/assets` 确认 5 张 png 都在 |
| 仓库体积异常大 | 误提交了 `node_modules` / `data` / `.libs` | `git rm -r --cached <目录>`，然后补进 `.gitignore` |
| 中文文件名乱码 | 无 | 本项目文件名全为 ASCII，不受影响 |

---

## 8. 推完之后：作业提交清单

- [ ] 仓库链接（公开可访问、未登录也能看）
- [ ] README 里的运行方式你自己照着跑通过一遍（`docker compose up`）
- [ ] 一次真机调用的截图（把 `.env` 的 `MOCK_LLM` 改成 0、填上百炼 Key，截"模型用量"页的 `request_id`）
- [ ] 60 秒演示视频（按 README 的"三步走"顺序录）
- [ ] 答辩 PPT：痛点 → 产品 → 架构 → 阿里云接入 → 工程与开源 → 局限与伦理

> 提醒：**不要**把 `.env` 或真实简历提交到仓库。仓库是公开的，Key 泄露会被盗刷额度。