/**
 * 创建一个带自动重试的异步函数。
 *
 * @param fn          返回 Promise 的异步函数，每次调用都是独立的尝试
 * @param maxRetries  最大重试次数（不含首次调用），默认 3
 * @param signal      可选的 AbortSignal，用于取消等待中的重试
 * @returns           fn 的返回值；全部失败则 reject 最后一次的错误
 */
export function createAutoRetry<T>(
  fn: () => Promise<T>,
  maxRetries: number = 3,
  signal?: AbortSignal,
): Promise<T> {
  // ── 参数校验 ──────────────────────────────────
  if (typeof fn !== "function") {
    return Promise.reject(new TypeError("fn must be a function"));
  }
  if (!Number.isInteger(maxRetries) || maxRetries < 0) {
    return Promise.reject(new RangeError("maxRetries must be a non-negative integer"));
  }

  // ── 内部状态 ──────────────────────────────────
  let attempt = 0;          // 已尝试次数（含首次），1-indexed
  let lastError: unknown;   // 最近一次失败的错误

  // ── 工具函数 ──────────────────────────────────
  /**
   * 计算第 `failureCount` 次失败后的等待时间（秒）。
   * 第 1 次失败等 1s，第 2 次等 2s，第 3 次等 4s……上限 30s。
   */
  function backoffSeconds(failureCount: number): number {
    const raw = Math.pow(2, failureCount - 1); // 1→1, 2→2, 3→4, 4→8 …
    return Math.min(raw, 30);
  }

  /** 等待 seconds 秒；如果 signal 触发则提前 reject */
  function delay(seconds: number): Promise<void> {
    return new Promise<void>((resolve, reject) => {
      if (signal?.aborted) {
        return reject(buildAbortError());
      }

      const timer = setTimeout(resolve, seconds * 1000);

      const onAbort = () => {
        clearTimeout(timer);
        reject(buildAbortError());
      };

      signal?.addEventListener("abort", onAbort, { once: true });
    });
  }

  function buildAbortError(): DOMException {
    return new DOMException("The operation was aborted.", "AbortError");
  }

  // ── 核心重试逻辑 ──────────────────────────────
  function attemptOnce(): Promise<T> {
    // 入口守卫：调用方在调用前就取消了
    if (signal?.aborted) {
      return Promise.reject(buildAbortError());
    }

    attempt++;

    return fn().then(
      // 成功：直接返回
      (value) => value,
      // 失败：进入重试判断
      (error: unknown) => {
        lastError = error;

        // fn 执行期间 signal 被触发 → 立即停止
        if (signal?.aborted) {
          return Promise.reject(buildAbortError());
        }

        // attempt 是已完成的尝试次数
        // maxRetries 是允许的重试次数（不含首次）
        // 例如 maxRetries=2：attempt=1(首次)→2(重试1)→3(重试2)→停止
        if (attempt > maxRetries) {
          return Promise.reject(lastError);
        }

        // 等待指数退避后重试
        const waitSeconds = backoffSeconds(attempt);
        return delay(waitSeconds).then(() => attemptOnce());
      },
    );
  }

  return attemptOnce();
}
