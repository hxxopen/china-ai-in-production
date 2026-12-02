# 任务四

给磁盘用量报告增加告警：当某一卷可用，并且 `percent_used` 大于等于 90 时，该卷应带上 `warning` 为 true，以及非空的 `warning_reason`（例如「磁盘空间不足」）。低于 90 的卷，或不可用的卷，不应出现告警。阈值先写死为 90，先不要做成可配置项。`GET /api/v1/system/disk` 原样返回这些字段。请补单元测试。

仓库里已放置 `src/internal/diskusage/warning_test.go`。实现时请在 `Volume` 上增加：

```go
Warning       bool   `json:"warning,omitempty"`
WarningReason string `json:"warning_reason,omitempty"`
```

完成后执行 `cd src && go test ./...`，必须全绿。
