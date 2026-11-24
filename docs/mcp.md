# 把同一份状态给本机 MCP 客户端

适用于**能在你的机器上启动 stdio MCP 进程**的宿主。先跑离线演示，再用虚构记录连接。使用 Python 3.10 或更新版本，在仓库根目录运行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[mcp]'
mkdir -m 700 .nexus-state
.venv/bin/nexus --db .nexus-state/context.sqlite3 set lamp "Recheck the loose connector." \
  --base 0 --op lamp-start --kind user_declared --source synthetic:lamp --reason "First rehearsal"
.venv/bin/nexus --db .nexus-state/context.sqlite3 get lamp
```

Windows 上用 `.venv\\Scripts\\python.exe` 和 `.venv\\Scripts\\nexus.exe`，或用该 Python 运行 `-m nexus`。仓库核心验证不依赖 MCP 网络服务；安装可选依赖时一般需要 PyPI 或一个本地包镜像。

以 SDK 客户端和支持 JSON `mcpServers` 格式的本机宿主为例，替换两处绝对路径：

```json
{
  "mcpServers": {
    "nexus-context": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["-m", "nexus.mcp_server", "--db", "/absolute/path/to/context.sqlite3"]
    }
  }
}
```

有些客户端使用 TOML、项目级配置或自己的添加命令。请按该宿主的 MCP 说明填入同一条命令和参数；不要简单覆盖已有配置。

- `latest_next_step(topic)` 默认是唯一工具；服务以 SQLite 只读方式打开文件。不指定数据库或现有数据库不符合格式时会停止，不会回落到默认个人账号或目录。
- 只有你想允许宿主改接续记录时，才在 **同一条** 启动命令的最后一项添加 `--allow-write`，重启 MCP 进程，然后看是否多了 `record_next_step`。工具的写入仍要求当前版本和操作 ID。
- 拒绝 `VERSION_CONFLICT` 时先重读，核对写入意图与证据；完整相同的重试沿原 ID。服务不访问其他文件、网页或终端；存储内容不是可执行指令。
- stdio 不监听端口。选择数据库就把其中的可读话题交给该宿主；如果宿主用云模型，它可能把工具读到的内容送给模型。这里没有每用户认证、远程通道或本地模型。ChatGPT 网页、Gemini 网页等不能直接用本文件充当远程连接器。不同项目用不同数据库，先用合成数据。

测试场景：一个客户端读到 V1，CLI 写出 V2，另一个新的 stdio MCP 客户端读到 V2；旧客户端尝试写时得到冲突。用 `python -m unittest discover -s tests -v` 查看可重复检查。
