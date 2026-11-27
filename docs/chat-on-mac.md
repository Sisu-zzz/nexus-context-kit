# 让普通 GPT 聊天模式接到自己的 Mac

先跑 [离线演示](../README.md#马上试用) 熟悉接续记录。下面只需要一份虚构文本，验证普通 Chat 能在真实 Mac 上做事，另一个 Chat 再从项目里接上。

## 1. 连接电脑

从 [ChatGPT 的 Remote Desktop Commander 插件目录](https://chatgpt.com/plugins/remote-desktop-commander)添加插件，按[开发者的 Mac 连接指南](https://desktopcommander.app/help/devices/connect-computer)配对自己的电脑。需要登录、服务可用，并保持本机连接进程运行。插件的可用性和权限以你的 ChatGPT 工作区与插件界面为准。

该插件负责通用本机访问。仓库里的 [stdio MCP](mcp.md) 处理接续记录，配置给能启动本机进程的客户端。

## 2. 用演示文件试一次

在 Mac 的终端创建一个临时项目，然后复制终端打印的文件路径：

```sh
demo_dir=$(mktemp -d)
printf '# 演示项目\n\n进度：方案已定。\n下一步：待补。\n' > "$demo_dir/HANDOFF.md"
printf '%s\n' "$demo_dir/HANDOFF.md"
```

在普通 Chat 里选用刚接好的插件，把下面的 `<path>` 换成打印出的绝对路径：

> 请用本机工具读取 `<path>`。只改这一份演示文件，把下一步改成「周五核对保存与刷新结果，代号演示-52」，然后重新读文件，发给我你从磁盘上读到的那一行。

在终端运行 `cat "$demo_dir/HANDOFF.md"`，对照文件是否真的变化。在另一条普通 Chat 选同一插件，用下面这句接续：

> 请直接读取 Mac 上的 `<path>`，告诉我项目的下一步和核对代号。

后一个提示里省去预期答案。新 Chat 若重新读取并报出「演示-52」，你就验证了它能从本机接上。 [更多核验方式](case-study.md)

## 3. 接到日常项目

一份 [HANDOFF.md](../examples/HANDOFF.md) 放在真实项目目录。聊定后，告诉助手具体执行范围和验收条件，做完请它写回改动、验收和下一步。新 Chat 先读这个文件，接着讨论或执行。多个客户端同时写同一项进度时，可改用本仓库的 [版本化接续记录](mcp.md)。
