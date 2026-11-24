# 接续核心的结构

## 手动演练

先运行 `python3 nexus.py demo` 看完整流程。用下面三条命令可以自己写入同一个虚构项目，退出后再开一个终端读回来。初始版本 `0` 代表话题还不存在。

```sh
python3 nexus.py --db handoff-demo.sqlite3 set lamp 'Check the connector.' --base 0 --op lamp-create --kind user_declared --source example:lamp --reason 'First handoff'
python3 nexus.py --db handoff-demo.sqlite3 get lamp
python3 nexus.py --db handoff-demo.sqlite3 set lamp 'Run one cold start.' --base 1 --op lamp-verify --kind observed --source example:connector-check --reason 'Connector has been secured'
```

再运行第二条命令可看到版本 `2`。重试第三条命令得到原回执。若从版本 `1` 用一个新操作 ID 提交其他更新，程序会返回 `VERSION_CONFLICT` 并保留版本 `2`。之后可以换成自己的项目话题和库路径。Windows 若用 `py -3` 启动 Python，替换命令中的 `python3` 即可。

## 数据与写入

手工层是 Markdown 交接卡；程序层是对「下一步」的一次有据更新。它们是两种起步方式。项目决定、实验数据、教材、聊天记录都可以留在各自原处。使用 SQLite 协议后，Markdown 如果还在，只作为渲染的摘要或链接。

```text
Agent A / CLI A   ── 基于已知版本提交 ───┐
Agent B / CLI B   ── 按主题读取最新 ─────┼── NEXUS 进程 ── 显式指定的一份 SQLite
有本机 stdio 的宿主 ── 两个窄工具 ───────┘
```

1. `get <topic>` 读取最新版本。尚无记录为版本 0。内容由调用方提供，不自动推断身份或学习掌握程度。
2. `set` 需要基准版本、唯一操作 ID、下一步、证据类型、来源和原因。`observed` 是有证据的观察，`user_declared` 是用户选定或自述，`inference` 是推断。枚举只能约束标签，不能判断陈述真假。
3. 一笔 SQLite `BEGIN IMMEDIATE` 事务核对旧版本、更新记录、保存回执。两笔不同操作同时基于同一版，只有一笔能提交。
4. 完全相同的操作 ID 和参数再次提交，只返回原回执。相同 ID 改了参数是 `OPERATION_ID_CONFLICT`；新 ID 基于旧版本是 `VERSION_CONFLICT`。冲突后应重新读取和审查；不要自动换成新版本强推。
5. `receipt <operation-id>` 查看原操作回执；其中有操作前后的值。它是留痕，没有提供回滚 API、删除历史、分支合并或云同步。涉及敏感文本时，旧值也留在数据库，不能指望改现值就抹掉历史。

演示用多个 CLI 进程和新建的临时文件，可完全离线；示例台灯是虚构的。真实数据库通过 `--db` 显式选择，在自己的本机目录里创建。初始化拒绝使用其它应用的 SQLite。新文件按 Unix 用户私有权限创建；已有文件、父目录、备份和同步权限仍由维护者管理。
