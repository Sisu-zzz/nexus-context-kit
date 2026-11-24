# 依赖、许可与资产

- 离线起步：Python 3.10+ 和它自带的 SQLite 模块。此仓库不重新分发 Python 或 SQLite，不需要第三方运行时包。
- 可选 stdio MCP：由包管理器从 PyPI 安装 [MCP Python SDK 1.30.0](https://pypi.org/project/mcp/1.30.0/)（MIT），带 SDK 自身的传递依赖。项目只固定直接依赖版本，不打包依赖源码；传递依赖按目标环境解析。打包工具 setuptools 仅用于安装时构建。
- NEXUS 提供的代码、文档与网页候选附 [MIT 许可](../LICENSE)。网页使用系统字体与项目自身绘制的元素，不随库分发字体、外部照片或平台素材。
- 私有系统的 Desktop Commander、账户连接、浏览器工具和操作日志未复制进此仓库。相邻方案的链接只用于说明思路和分工，不表示依赖、移植、背书或合作。
