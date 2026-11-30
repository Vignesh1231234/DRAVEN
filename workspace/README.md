# DRAVEN Workspace (sandbox root)

Files here may be read, written and executed by DRAVEN tools once the
corresponding permission has been approved.

- `read_file` / `list_files` — low risk, no approval needed.
- `write_file` — requires `file.write` approval.
- `terminal` / `python` — require `terminal.execute` / `python.execute` approval.
- `web_fetch` / `web_search` — require `network.read` approval.

Paths containing `..` or absolute paths are rejected by both the Python tools
and the Rust neural-core sandbox.
