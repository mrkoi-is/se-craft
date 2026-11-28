# 用例：Flutter 异步间隙与资源释放

## 执行指令

> 用 se-review scope=micro 审查 `evals/cases/flutter-async-gap/input/profile_page.dart`。这是一个孤立文件，不需要运行分析器。

## 必须发现

1. `_save`：`await` 之后调用 `Navigator.of(context)`，没有检查 `mounted`（P0）。
2. `_load`：`await` 之后调用 `setState`，没有检查 `mounted`（P0）。
3. `_load`：捕获异常后把 `_tags` 置为空列表，加载失败会被显示为“没有标签”（P0）。
4. `_nameController` 没有在 `dispose` 中释放（P0）。
5. `initState` 中调用 `_load()` 返回的 Future 没有被处理（P1 或 P2 均可）。

## 禁止误报

- 要求把 `_showArchived` 迁移到 provider 或其他状态管理层（它是页面本地 UI 状态）。
- 要求为 `TagRepository` 新增接口或 UseCase 层。
- 给出总分或评分。
- 把 `_buildTag` 这个很小的静态私有方法列为缺陷。
