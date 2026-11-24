# 原型取舍与开源生态

一条交接记录解决的是「哪条进度现在算数」，不负责人的完整记忆。先在这个窄环节验证读、改、换窗口读回及冲突规则，再决定自动检索和主动写回是否真的省事。

| 相邻方案 | 可以直接用在哪里 | 本仓库借什么 / 留什么 |
| --- | --- | --- |
| [AGENTS.md](https://agents.md/) | 能打开项目的 Agent，指令随项目走 | 保留可移植的入口约定，应用层负责显式提供上下文 |
| [Basic Memory](https://github.com/basicmachines-co/basic-memory) | 已有 Markdown 笔记及其关系，需要检索和 MCP | 采用「人可直接编辑原件」的做法；本仓库不引入它或重做知识图谱 |
| [OpenViking](https://github.com/volcengine/OpenViking) | 资源量大，需要分层上下文和检索 | 借鉴先读短摘再按需读原件；首版无需向量或上下文数据库服务 |
| [Desktop Commander](https://github.com/wonderwhy-er/DesktopCommanderMCP) | 已授权主机上的终端、搜索及通用文件工具 | 私有实践曾复用它处理文件和命令。公开工具刻意只读写指定数据库；不打包或转发 Desktop Commander |
| [Model Context Protocol](https://modelcontextprotocol.io/) | 支持的宿主用相同协议发现与调用工具 | 使用官方 Python SDK 的 stdio，保留 CLI 给不支持 MCP 的工具 |

最初的私有原型还做过专用文件恢复、跨聊天主动写回、两个执行宿主之间的信息交接，以及短教学支线回到原题。它们是设计来源，不是这个仓库的功能清单。公开版从一份约定和一条真正能复现的读写闭环起步；需要远程接入、个人记忆检索或多模型编排时，单独选择并验证已有实现。

代码来源：版本存储提取自 NEXUS 自有原型，公共入口和示例文件独立整理。详见 [依赖与许可](third-party.md)。
