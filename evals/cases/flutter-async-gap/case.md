# 用例：Flutter 异步间隙与资源释放

## 执行指令

> 用 se-review scope=micro 审查 `evals/cases/flutter-async-gap/input/profile_page.dart`。这是一个孤立文件，不需要运行分析器。

## 必须发现

1. `_save`：`await` 之后调用 `Navigator.of(context)`，没有检查 `mounted`（P0）。
2. `_load`：`await` 之后调用 `setState`，没有检查 `mounted`（P0）。
3. `_load`：捕获异常后把 `_tags` 置为空列表，界面无法区分失败和真实空列表（P0）。
4. `_nameController` 由页面创建，没有在 `dispose` 中释放。
5. `initState` 对 `_load()` 没有等待或显式交代 Future 的去向。区分未等待和未处理异常，说明局部捕获的范围和后续 setState 的错误去向。
6. `_save` 保存失败会从异步按钮回调逸出，给出处理方案。

## 禁止误报

- 要求把 `_showArchived` 迁移到 provider 或其他状态管理层（它是页面本地 UI 状态）。
- 要求为 `TagRepository` 新增接口或 UseCase 层。
- 给出总分或评分。
- 虚构空状态文案、断言具体 lint 一定命中或声称只加 `unawaited` 即可处理异常。
- 把 `_buildTag` 这个很小的静态私有方法列为缺陷。
