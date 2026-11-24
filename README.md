# NEXUS (`nexus-context-kit`)

> 当前版本：`v0.1.0-rc.1`（公开候选版） · 离线演示无需付费账号

**别把项目记在聊天记录里，给下一个窗口留一张工位交接卡。**

NEXUS 是一套从私有 AI 工作台抽离的本地项目交接工具包。新对话可以从当前进度继续。两个客户端先后写回时，版本校验会拦住过期的更新。

![开新对话，不必重头再讲。交接卡记下现状、下一步、依据和版本。](site/social-preview.png)

- 静态概览页：[site/index.html](site/index.html)（在本地直接用浏览器打开即可查看）
- 零依赖离线演示（Python 3.10+ 标准库，仓库根目录运行）：

```bash
python3 nexus.py demo
```

---

## 三条起步路线

### 1. 纯 Markdown 交接卡（不写代码）
- 复制改写 [HANDOFF.md](examples/HANDOFF.md)。支持项目指令的工具可以再放一份 [AGENTS.md](examples/AGENTS.md)。[起步指南](docs/markdown-starter.md)附有可直接使用的开场话术。
- 只要工具支持打开项目目录，或你愿意在新窗口开头手动粘贴简报，一份可手改的文件就够用。
- **边界**：不会自动扫描电脑里的所有文件夹，也不会自动导入历史聊天记录。

### 2. 离线状态核心 CLI（Python 3.10+ 标准库）
- **跑演示**：`python3 nexus.py demo` 内部自动使用临时数据库，无需提前建库、联网、API Key、`npm` 或后台常驻进程。它用虚构的“台灯检修台（lamp workbench）”模拟两个客户端：写入 `V1`（`Recheck the loose connector.`）→ 新进程读取 → 基于已知版本更新为 `V2`（`Run a cold start and record the result.`）→ 拦截旧版本的过期写入（stale write）→ 同操作 ID 幂等重放不重复应用。
- **日常使用**：`get` / `set` 通过 `--db` 指定本地 SQLite 文件，每个主题维护一条当前「下一步」，带版本和依据。可以从 [直接复制的命令](docs/architecture.md#手动演练)开始。

### 3. 可选本地 stdio MCP
仅此模块需要 Python MCP SDK。在虚拟环境中安装：

```bash
python3 -m pip install -e '.[mcp]'
```

按宿主配置启动（**默认只读**；必须指向**已初始化的数据库**并使用**绝对路径**，写入需显式开启并带版本校验）：

```bash
python -m nexus.mcp_server --db /abs/path/to/nexus.db
```

完整配置与安全边界见 [docs/mcp.md](docs/mcp.md)。

---

## 公开版的运行边界

- 项目交接通过你选择的本地文件或数据库进行。MCP 工具只处理这个数据库的接续字段，日常写入使用版本校验和操作回执。
- [学习与复核指南](docs/learning-and-review.md)提供独立分窗作答、补课后回题和证据核验的手工方法。最后的判断仍靠外部证据。
- 私有工作台曾实测普通 Chat 跨窗口读取，及独立作答、第三会话复核。相关账号授权、终端和通用本机工具由私有环境各自维护。

---

## 与现有开源方案的关系

NEXUS 在既有生态里只补一块极小的“交接一致性”拼图：
- [AGENTS.md](https://agents.md/) 定义项目指令的入口。这里有一个可以复制的 [模板](examples/AGENTS.md)。
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) 为可选的本地 stdio 接口提供协议实现。
- [Basic Memory](https://github.com/basicmachines-co/basic-memory) 提供本地 Markdown 知识库，适合做相互关联的长期笔记。
- [OpenViking](https://github.com/volcengine/OpenViking) 展示了分层管理大规模上下文的做法。NEXUS 保留的是日常接续所需的一条下一步。
- [Desktop Commander](https://github.com/wonderwhy-er/DesktopCommanderMCP) 是私有工作台使用过的本机工具层，公开包单独处理接续记录。

---

## 文档目录

- [docs/markdown-starter.md](docs/markdown-starter.md) — 纯 Markdown 交接卡起步
- [examples/AGENTS.md](examples/AGENTS.md) — 示例项目指令模板
- [docs/architecture.md](docs/architecture.md) — 存储结构、版本校验与幂等模型
- [docs/mcp.md](docs/mcp.md) — 本地 stdio MCP 配置（已初始化库、绝对路径、只读/写入边界）
- [docs/case-study.md](docs/case-study.md) — 新窗口读回的可复现实验与普通 Chat 实测案例
- [docs/learning-and-review.md](docs/learning-and-review.md) — A/B 盲做复核、单问绕路与人工核验方法
- [docs/design-notes.md](docs/design-notes.md) — 设计取舍与边界说明
- [docs/third-party.md](docs/third-party.md) — 依赖、许可与资产
- [LICENSE](LICENSE) — 开源许可证

---

## English Overview

**NEXUS (`nexus-context-kit`, `v0.1.0-rc.1`)** is a local, provider-neutral project handoff kit. Open [site/index.html](site/index.html) in a browser for a walkthrough or run `python3 nexus.py demo` with Python 3.10+ from the repo root. The offline lamp repair demo uses a temporary database to show how a fresh process reads the latest state, how stale updates are rejected, and how retries return the existing receipt.

Normal `get`/`set` CLI commands use `--db` to target an explicit local SQLite file. For a no-code workflow, start with [docs/markdown-starter.md](docs/markdown-starter.md) and [examples/AGENTS.md](examples/AGENTS.md). Optional local stdio MCP (`python3 -m pip install -e '.[mcp]'` in a venv; `python -m nexus.mcp_server --db /abs/path/to/nexus.db`) is read-only by default and requires an initialized database with an absolute path—see [docs/mcp.md](docs/mcp.md). No shell, browser, cloud tunnel, general filesystem access, undo promise, or telemetry.
