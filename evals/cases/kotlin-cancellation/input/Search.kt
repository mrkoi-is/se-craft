// 约定：清除查询会取消旧任务。取消后不得再发布任何结果。
// gateway.fetch() 是可取消的挂起函数，可能以 CancellationException 结束。
interface Gateway {
    suspend fun fetch(): List<String>
}

class Search(private val gateway: Gateway) {
    suspend fun load(): List<String> =
        runCatching { gateway.fetch() }.getOrThrow()

    suspend fun refresh(publish: (List<String>) -> Unit) {
        val rows = runCatching { gateway.fetch() }.getOrDefault(emptyList())
        publish(rows)
    }
}
