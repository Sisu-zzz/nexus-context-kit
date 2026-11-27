# 把 GPT「聊天模式」当 Agent 用

**聊定了，就在原来的对话里说「照这个做」。执行结果留在本机项目里，下一个 Chat 打开就能接着做。**

NEXUS 提供本地项目接续工具，以及一条让普通 Chat 操作自己 Mac 的接入路线。拿来接续的是项目里的**当前进度、验收依据和下一步**，你可以换窗口、换助手，再读同一份记录。

[马上试用](#马上试用) · [让普通 Chat 操作 Mac](docs/chat-on-mac.md) · [接入 MCP 客户端](docs/mcp.md) · [English](README.en.md)

## 马上试用

需要 **Python 3.10+** 和 Git。演示使用临时数据库，无需 API Key、模型或后台服务。

```bash
git clone https://github.com/Sisu-zzz/nexus-context-kit.git
cd nexus-context-kit
python3 nexus.py demo
```

![离线终端演示：新进程读到 V2，基于旧版本的写入返回 VERSION_CONFLICT。](assets/quickstart.gif)

两个独立进程模拟两个客户端。第一个更新进度，第二个冷启动读到 V2。基于 V1 的写入被拒绝，同一操作重试会拿回原回执。你可以在终端复核这三个结果。

## 你想先跑哪一步

| 想做的事 | 从这里开始 |
| --- | --- |
| 普通 Chat 直接改我 Mac 上的项目 | [接上 Remote Desktop Commander，先验一份演示文本](docs/chat-on-mac.md) |
| 打开新对话，让它知道上次做到哪 | [复制一张 Markdown 交接卡](docs/markdown-starter.md)，搭配 [AGENTS.md](examples/AGENTS.md) 让支持的工具先读它 |
| 让本机 Agent 客户端可靠地更新同一个进度 | [配置本地 stdio MCP](docs/mcp.md)，或先试两条 [CLI 读写命令](docs/architecture.md#手动演练) |

## 实际怎么用

> 照这个做。验完，把改了什么、怎么验的、下一步是什么留在项目里。

我们实测过一个网页草稿：普通 Chat 修改本机原件、重跑测试，保存后刷新还能读回原内容。另开普通 Chat，再让它先读项目记录，它指出了结果和下一步。 [完整案例和复现方式](docs/case-study.md)

GitHub 上这个包包含 **Markdown 模板、SQLite CLI 和可选的本地 stdio MCP**。ChatGPT 网页访问 Mac 由你单独连接的第三方工具提供。stdio 接口默认只读，选择开启写入时仍要求当前版本和操作 ID。 [工具的边界](docs/mcp.md)

## 往下看

- [跨会话独立复核与学习用法](docs/learning-and-review.md)
- [版本冲突、幂等和数据结构](docs/architecture.md)
- [参与贡献](CONTRIBUTING.md) · [依赖与素材](docs/third-party.md) · [MIT 许可](LICENSE)

如果它让你少重讲一次项目背景，欢迎给仓库一颗 ⭐。遇到复现问题，欢迎带上宿主、Python 版本和最短步骤发 [Issue](https://github.com/Sisu-zzz/nexus-context-kit/issues/new)。
