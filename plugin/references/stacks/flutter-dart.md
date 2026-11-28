# Flutter / Dart 规则胶囊

适用：`.dart` 文件。优先级低于项目契约（例如项目规定的状态管理方案和目录分层）。

官方依据：[Effective Dart](https://dart.dev/effective-dart)、[Flutter 应用架构指南](https://docs.flutter.dev/app-architecture)、[Dart lint 规则](https://dart.dev/tools/linter-rules)、[Riverpod 文档](https://riverpod.dev)。

## 正确性（多为 P0 候选）

| 规则 | 识别 | 修正 | 依据 |
| --- | --- | --- | --- |
| 异步间隙后使用 BuildContext | `await` 之后调用 `Navigator.of(context)`、`ScaffoldMessenger.of(context)` 等，没有检查 `context.mounted`（State 内为 `mounted`） | await 后先检查；或在 await 前取出所需对象 | lint `use_build_context_synchronously` |
| await 后 setState | `await` 之后直接 `setState`，没有检查 `mounted` | 先检查 `mounted` | Flutter API 文档 |
| Notifier 在 await 后写 state | Notifier / AsyncNotifier 方法中 await 后直接 `state = …` | 检查 `ref.mounted`；必要时用请求序号丢弃过期结果 | Riverpod 3 文档 |
| 资源未释放 | State 中创建的 `TextEditingController`、`StreamSubscription`、`Timer`、`AnimationController` 没有在 `dispose` 释放；provider 创建的资源没有 `ref.onDispose` | 创建方负责释放；借用方只取消自己的订阅 | Flutter API 文档 |
| 失败被显示为空 | `asyncValue.value ?? []`；catch 后赋值空列表 | 用 `when` 或 switch 区分 loading / error / data；派生数据用 `whenData` | — |
| 未处理的 Future | 调用返回 Future 的函数，既不 await 也没显式 `unawaited()` | await，或 `unawaited()` 并说明原因 | lint `unawaited_futures`、`discarded_futures` |
| build 中有副作用 | 在 build 里发请求、写存储、导航、弹窗 | 移到事件回调、`initState` 或 `ref.listen` | Flutter 文档 |
| 吞掉异常 | `catch (_) {}`，或捕获后既不记录也不传播 | 只捕获能处理的具体类型，其余向上传播 | Effective Dart（错误处理） |
| 滥用空断言 | 业务数据上大量使用 `!` | 用模式匹配或提前返回处理 null | Effective Dart |
| UI isolate 上做重计算 | 在 build 或回调里解析大 JSON、处理图片 | `Isolate.run` 或 `compute` | Flutter 性能文档 |

## Riverpod（项目采用时）

- build 中用 `ref.watch`，事件回调中用 `ref.read`，SnackBar、导航等副作用用 `ref.listen`。
- 生成的 provider 默认自动销毁；需要跨路由保留时显式 keepAlive，并写明清理时机。
- family 参数要正确实现相等性，不要用每次 build 都新建的对象作参数。

## 结构与可读性（多为 P1 / P2）

- **Widget 拆分**：需要独立重建、`const` 优化或复用的子树，提取为 Widget 类；很小的静态片段可以保留私有方法。不要为了缩短 build 而拆出大量相互依赖的 `_buildX()`。
- **状态放置**：只属于单个页面、离开即丢弃的 UI 状态（筛选、展开）留在 Widget；查询、提交、跨页面状态交给状态管理层。
- **类型建模**：互斥状态用 `sealed class` 加穷尽 `switch` 表达式；ID、金额等用 `extension type` 或值对象，避免裸 String / int。
- **不可变数据**：状态对象字段为 final，不对外暴露可变集合引用。
- **接口按需提取**：只有一个实现、且没有测试替身需求的类，不必提取 `abstract interface class`。
- **生成文件**（`*.g.dart`、`*.freezed.dart` 等）不审查、不修改。
