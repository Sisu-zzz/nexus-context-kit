# NEXUS — Pick up where the last chat left off

**Give the next chat your project's current state, evidence, and next step.** NEXUS gives your tools a shared handoff on disk and rejects updates based on a stale version.

[中文首页](README.md) · [Local MCP setup](docs/mcp.md) · [MIT](LICENSE)

## See it run

Requires Git and Python 3.10+. This example uses a temporary database and runs offline without a model or API key.

```sh
git clone https://github.com/Sisu-zzz/nexus-context-kit.git
cd nexus-context-kit
python3 nexus.py demo
```

![Offline demo: a fresh process reads V2 and a stale write returns VERSION_CONFLICT.](assets/quickstart.gif)

The demo uses two separate processes. One updates the project, the other reads the new version, and a stale update is rejected. Retrying the same operation returns its original receipt.

## Use it with a real project

- **Markdown:** copy [HANDOFF.md](examples/HANDOFF.md). Have a new chat read it before assigning work.
- **CLI:** keep one current next step per topic in an explicit local SQLite database. [Example commands](docs/architecture.md#手动演练)
- **MCP:** point a local stdio client at that database. The server starts read-only. [Setup and write behavior](docs/mcp.md)
- **Ordinary ChatGPT on a Mac:** [repeat the file write and readback experiment](docs/chat-on-mac.md) with a separately connected Remote Desktop Commander plugin. The local stdio server and browser plugin are separate integrations.

```text
Do the work we just agreed on. When you've verified it,
leave what changed, how you checked it, and the next step in HANDOFF.md.
```

[See the worked example](docs/case-study.md) · [Contributing](CONTRIBUTING.md)
