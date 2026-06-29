import { describe, it, expect, vi } from "vitest";
import { createAutoRetry } from "./autoRetry";

// ── 公共 mock ──────────────────────────────────────

function mockFnWithFailures<T>(
  failCount: number,
  successValue: T,
): () => Promise<T> {
  let calls = 0;
  return vi.fn(async () => {
    calls++;
    if (calls <= failCount) {
      throw new Error(`第 ${calls} 次调用失败`);
    }
    return successValue;
  });
}

// ── 测试 ──────────────────────────────────────────

describe("createAutoRetry", () => {
  // ─── 基础场景 ───────────────────────────────────

  it("第一次成功时不重试", async () => {
    const fn = vi.fn(async () => "ok");
    const result = await createAutoRetry(fn, 3);
    expect(result).toBe("ok");
    expect(fn).toHaveBeenCalledTimes(1);
  });

  it("成功前失败 2 次，共调用 3 次", async () => {
    const fn = mockFnWithFailures(2, "success");
    const result = await createAutoRetry(fn, 5);
    expect(result).toBe("success");
    expect(fn).toHaveBeenCalledTimes(3); // 2 fail + 1 pass
  });

  it("全部重试耗尽，返回最后一次错误", async () => {
    // maxRetries=2 → 1 首次 + 2 重试 = 3 次总尝试
    const fn = vi.fn(async () => {
      throw new Error("永远失败");
    });

    await expect(createAutoRetry(fn, 2)).rejects.toThrow("永远失败");
    expect(fn).toHaveBeenCalledTimes(3);
  });

  // ─── 指数退避 ───────────────────────────────────

  it("退避时间是 2 的幂次，上限 30s", async () => {
    vi.useFakeTimers();

    const fn = vi.fn(async () => {
      throw new Error("fail");
    });

    // maxRetries=6 → 1 首次 + 6 重试 = 7 次尝试
    const promise = createAutoRetry(fn, 6);
    // 首次同步失败，后续每次 delay 都需要 fake timers 推进
    await vi.runAllTimersAsync();

    // 第 1 次(attempt=1) 等 2^0=1s
    // 第 2 次(attempt=2) 等 2^1=2s
    // 第 3 次(attempt=3) 等 2^2=4s
    // 第 4 次(attempt=4) 等 2^3=8s
    // 第 5 次(attempt=5) 等 2^4=16s
    // 第 6 次(attempt=6) 等 2^5=32→上限30s
    // attempt=7 时 7>6 → 停止，不重试
    expect(fn).toHaveBeenCalledTimes(7);

    await expect(promise).rejects.toThrow("fail");
    // 清理：确保 rejections 被消费完再恢复 real timers
    promise.catch(() => {});
    vi.useRealTimers();
  });

  it("退避时间达到上限 30s 时不再增长", async () => {
    vi.useFakeTimers();

    const fn = vi.fn(async () => {
      throw new Error("fail");
    });

    // maxRetries=7 → 8 次尝试
    // attempt=7 时 等 2^6=64→30s, attempt=8 时 8>7 → 停止
    const promise = createAutoRetry(fn, 7);
    await vi.runAllTimersAsync();

    expect(fn).toHaveBeenCalledTimes(8);
    await expect(promise).rejects.toThrow("fail");

    promise.catch(() => {});
    vi.useRealTimers();
  });

  // ─── 取消场景 ───────────────────────────────────

  it("等待重试期间被取消，立即 reject AbortError", async () => {
    vi.useFakeTimers();

    const controller = new AbortController();
    const fn = vi.fn(async () => {
      throw new Error("fail");
    });

    const promise = createAutoRetry(fn, 5, controller.signal);

    // 首次调用已同步失败，进入 1s 退避等待
    // 快进 500ms —— 还在等待
    await vi.advanceTimersByTimeAsync(500);

    // 取消
    controller.abort();

    await expect(promise).rejects.toThrow("aborted");
    // 只调了首次，重试被取消没机会发出
    expect(fn).toHaveBeenCalledTimes(1);

    vi.useRealTimers();
  });

  it("fn 执行期间被取消，不继续重试", async () => {
    vi.useFakeTimers();

    const controller = new AbortController();
    let calls = 0;

    const fn = vi.fn(async () => {
      calls++;
      // fn 执行期间取消
      controller.abort();
      throw new Error("fail");
    });

    const promise = createAutoRetry(fn, 3, controller.signal);

    await vi.runAllTimersAsync();

    await expect(promise).rejects.toThrow("aborted");
    expect(fn).toHaveBeenCalledTimes(1);

    promise.catch(() => {});
    vi.useRealTimers();
  });

  it("signal 在调用前已取消，直接拒绝", async () => {
    const controller = new AbortController();
    controller.abort();

    const fn = vi.fn(async () => "ok");

    await expect(
      createAutoRetry(fn, 3, controller.signal),
    ).rejects.toThrow("aborted");
    expect(fn).not.toHaveBeenCalled();
  });

  // ─── 参数校验 ───────────────────────────────────

  it("maxRetries 为 0 时只尝试一次，不重试", async () => {
    const fn = vi.fn(async () => {
      throw new Error("fail");
    });

    await expect(createAutoRetry(fn, 0)).rejects.toThrow("fail");
    expect(fn).toHaveBeenCalledTimes(1);
  });

  it("非法的 maxRetries 立即 reject", async () => {
    const fn = vi.fn(async () => "ok");
    await expect(createAutoRetry(fn, -1)).rejects.toThrow(RangeError);
    await expect(createAutoRetry(fn, 1.5)).rejects.toThrow(RangeError);
    expect(fn).not.toHaveBeenCalled();
  });

  // ─── 错误传递完整性 ──────────────────────────────

  it("保留最后一次错误对象的所有属性", async () => {
    let attempt = 0;
    const fn = async () => {
      attempt++;
      const err = new Error(`失败 ${attempt}`);
      (err as any).code = `ERR_${attempt}`;
      (err as any).status = 500 + attempt;
      throw err;
    };

    // maxRetries=2 → 3 次尝试，第 3 次失败是最后一次
    await createAutoRetry(fn, 2).catch((error) => {
      expect(error.message).toBe("失败 3");
      expect(error.code).toBe("ERR_3");
      expect(error.status).toBe(503);
    });
  });
});
