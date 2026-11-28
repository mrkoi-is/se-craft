# Android / Kotlin 规则胶囊

适用：`.kt`、`.kts`。Java 文件暂时只用通用规则加官方风格指南。

官方依据：[Kotlin 协程文档](https://kotlinlang.org/docs/coroutines-overview.html)、[Android 协程最佳实践](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)、[Android 应用架构指南](https://developer.android.com/topic/architecture)、[Kotlin 编码约定](https://kotlinlang.org/docs/coding-conventions.html)。

## 正确性（多为 P0 候选）

| 规则 | 识别 | 修正 |
| --- | --- | --- |
| 吞掉取消 | 用 `catch (e: Exception)` 或 `runCatching {}` 包住挂起调用，且没有重新抛出 `CancellationException` | 单独重新抛出 `CancellationException`，或只捕获具体异常类型 |
| 非结构化并发 | `GlobalScope.launch`；自建 `CoroutineScope` 却从不取消 | 使用 `viewModelScope`、`lifecycleScope`，或注入有明确生命周期的 scope |
| 主线程阻塞 | 在 Main 上做文件、数据库、网络或耗时 Binder 调用 | `withContext(注入的 IO dispatcher)`；挂起函数应可在主线程安全调用 |
| 硬编码 Dispatcher | 直接写 `Dispatchers.IO` | 通过注入提供，便于测试替换 |
| 收集 Flow 不感知生命周期 | 在 `lifecycleScope.launch` 中直接 `collect` | `repeatOnLifecycle(STARTED)`；Compose 中用 `collectAsStateWithLifecycle` |
| Context 泄漏 | ViewModel、单例或静态字段持有 Activity、View、Fragment | 使用 `applicationContext`，或不持有 |
| 滥用 `!!` | 业务数据上使用 `!!` | 安全调用、带消息的 `requireNotNull`、提前返回 |
| Receiver 中做耗时工作 | `BroadcastReceiver.onReceive` 里执行耗时任务 | 交给 WorkManager，或在时限内使用 `goAsync` |
| 暴露可变状态 | 对外暴露 `MutableStateFlow`、`MutableList` | 对外只暴露只读类型 |

## 结构

- **UI 状态**：用不可变 data class 或 sealed interface 表达；单向数据流（状态向下，事件向上）。
- **Compose**：状态提升，无状态 Composable 接收状态和回调；参数尽量保持稳定。
- **平台与厂商 API**：调用收拢在适配层，业务层不直接调用。
- **穷尽检查**：`when` 处理 sealed 类型时不写 `else` 分支。
- **接口按需提取**：有多个实现或需要测试替身时才提取。
