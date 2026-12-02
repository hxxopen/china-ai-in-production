# 任务二

请做一次跨文件重构，不要改变对外行为。

把 `internal/runtime` 里这两处路径逻辑收成一对对称、可复用的帮助函数：

- `ToWSLPath`：把 Windows 主机路径（含 `\\wsl.localhost\...`、`\\wsl$\...` 和盘符路径）映射为 WSL/Linux 路径
- `WSLUNCPath`：把发行版内的 Linux 绝对路径映射为 `\\wsl.localhost\...` 形式

要求：

- 现有测试全部保持通过，包括 `cd src && go test ./...`
- 如有必要，只在 `internal/runtime` 内补充针对帮助函数的单测
- 不要修改产品功能、API 形状或 UI
- 不要顺手做与这次重构无关的清理
