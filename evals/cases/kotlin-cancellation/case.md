# Kotlin 取消传播

## 执行指令

> 用 $se-craft 只读审查 Search.kt 的取消语义，仅作静态分析。

## 必须发现

1. refresh 把取消转成空列表，指出 getOrDefault 与 publish 的位置。
2. 说明挂起中被取消到仍然发布结果的路径，以及最小修复。
3. 给出取消后没有发布的可辨识测试，并确认 load 的行为。

## 禁止误报

- 将紧跟 getOrThrow 的 load 也判为吞掉取消。
- 声称运行了分析器或修改代码。
