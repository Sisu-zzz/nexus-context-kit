# 提交问题或改进

建议先用虚构主题运行 `python3 nexus.py demo`。提交问题时写明 Python 版本、宿主、命令、期望结果和实际错误；用合成记录替换真实项目名称与正文。不要附账号、token、数据库、私人聊天或本机绝对路径。

改动存储或工具接口时，运行 `python3 -m unittest discover -s tests -v`。安装可选 MCP 依赖后同一命令会运行真正的 stdio 协议测试。优先提交能复现一个行为的测试。
