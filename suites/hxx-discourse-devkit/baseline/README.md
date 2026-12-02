# 基准补丁

这是套件 `hxx-discourse-devkit` 的评测起点补丁，不是四个对照任务的一部分。

在 **hxxDiscourseDevKit 仓库根目录**应用，跑通测试后打上 `bakeoff-v0`：

```bash
git apply /path/to/china-ai-in-production/suites/hxx-discourse-devkit/baseline/hxxDiscourseDevKit-baseline-tests.patch
cd src && go test ./...
git add src/internal/runtime/manager.go src/internal/runtime/wsl_test.go \
        src/internal/httpx/httpx_test.go src/internal/diagnostics/counts_test.go
git commit -m "Fix ToWSLPath on non-Windows hosts and add baseline tests."
git tag bakeoff-v0
```

补丁内容：

- 修复 `ToWSLPath` 在非 Windows 主机上的路径解析
- 补充 `httpx`、`diagnostics` 单测

不要把 `tasks/` 里的失败测试、埋蛇补丁或新功能测试合进这个标签。
