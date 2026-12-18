# Python concurrent.futures 实战：线程池、进程池、超时与异常处理

> Day 25 · 2026-12-17 · 📝 笔记 Note
> 适用：Python 3.9+

## 1. 为什么用 concurrent.futures

- 标准库自带，用统一的接口管理一组线程或进程：提交任务 → 拿 `Future` → 取结果。
- **线程池 `ThreadPoolExecutor`**：适合 I/O 密集型任务（网络请求、读写文件、调用 API）。受 GIL 限制，但等待 I/O 时会释放 GIL，所以多线程仍能提速。
- **进程池 `ProcessPoolExecutor`**：适合 CPU 密集型任务（大量计算、图像处理、回测里的参数扫描）。每个进程有独立解释器，能真正用上多核。
- 和直接用 `threading` / `multiprocessing` 相比：不用手动管理线程生命周期、队列和锁，异常会保存在 `Future` 里，取结果时再抛出。

## 2. 基本用法：submit 与 map

```python
from concurrent.futures import ThreadPoolExecutor
import time

def fetch(url_id: int) -> str:
    time.sleep(0.1)              # 模拟网络请求
    return f"page-{url_id}"

# 推荐用 with：退出时自动 shutdown(wait=True)，等所有任务结束
with ThreadPoolExecutor(max_workers=4) as pool:
    # submit：提交单个任务，返回 Future
    fut = pool.submit(fetch, 1)
    print(fut.result())          # page-1

    # map：批量提交，结果顺序与输入顺序一致（不是完成顺序）
    print(list(pool.map(fetch, range(3))))   # ['page-0', 'page-1', 'page-2']
```

`max_workers` 怎么选：
- I/O 密集：可以比 CPU 核数多，常见 8～32，但要顾及对方服务的限流。
- CPU 密集（进程池）：默认就是 `os.cpu_count()`，一般不用改。

## 3. as_completed：谁先完成先处理谁

`map` 按输入顺序返回结果，如果第一个任务很慢，后面已完成的结果也要等它。需要"先完成先处理"时用 `as_completed`。

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

def work(n: int) -> int:
    time.sleep(0.05 * (3 - n))   # n 越大越快
    return n * n

with ThreadPoolExecutor(max_workers=3) as pool:
    futures = {pool.submit(work, n): n for n in range(3)}
    for fut in as_completed(futures):
        n = futures[fut]          # 用字典把 Future 映射回输入
        print(n, fut.result())
```

## 4. 超时与异常

- `future.result(timeout=秒)`：超时抛 `concurrent.futures.TimeoutError`（Python 3.10 起它就是内置 `TimeoutError` 的别名）。超时**不会**取消任务，任务仍在后台运行。
- 任务里抛出的异常不会让主程序立刻崩溃，而是在调用 `result()` 或迭代 `map` 时重新抛出。
- `future.exception()` 可以拿到异常对象而不抛出。

```python
from concurrent.futures import ThreadPoolExecutor

def risky(x: int) -> int:
    if x == 0:
        raise ValueError("x 不能为 0")
    return 10 // x

with ThreadPoolExecutor(max_workers=2) as pool:
    futs = [pool.submit(risky, x) for x in (2, 0, 5)]
    for f in futs:
        try:
            print("ok:", f.result(timeout=5))
        except ValueError as e:
            print("task failed:", e)
# ok: 5
# task failed: x 不能为 0
# ok: 2
```

⚠️ 常见坑：只 `submit` 不调用 `result()`，任务里的异常会被悄悄吞掉。批量任务结束前，记得逐个取结果或检查异常。

## 5. 进程池：CPU 密集型任务

进程池的用法和线程池几乎一样，把类名换掉即可。注意两点：
1. 传给进程的函数和参数必须能被 pickle 序列化，所以用顶层定义的函数，不要用 lambda 或嵌套函数。
2. 启动进程池的代码要放在 `if __name__ == "__main__":` 保护下（Windows / macOS 的 spawn 启动方式会重新导入主模块，否则会无限创建子进程）。

```python
from concurrent.futures import ProcessPoolExecutor

def count_primes(limit: int) -> int:
    sieve = bytearray([1]) * limit
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return sum(sieve)

if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        print(list(pool.map(count_primes, [1000, 10000, 100000])))
        # [168, 1229, 9592]
```

进程之间传递大数据有序列化开销：任务本身很轻时，多进程反而更慢，这时用线程或直接串行更好。

## 6. 取消任务

`future.cancel()` 只能取消**还在排队、尚未开始**的任务，已经开始运行的任务无法从外部强制停止。需要中途停止时，让任务自己定期检查一个标志。

```python
import time
from concurrent.futures import ThreadPoolExecutor

def slow(n: int) -> int:
    time.sleep(0.2)
    return n

with ThreadPoolExecutor(max_workers=1) as pool:
    running = pool.submit(slow, 1)   # 唯一的工作线程立刻开始执行它
    queued = pool.submit(slow, 2)    # 排队等待
    print(queued.cancel(), running.cancel())   # True False
    print(queued.cancelled())                  # True
```

## 7. 小结

| 场景 | 选择 |
|---|---|
| 网络请求、文件读写、调用外部 API | `ThreadPoolExecutor` |
| 大量计算、多核并行 | `ProcessPoolExecutor` |
| 需要大量并发连接、异步协议 | `asyncio`（见 Day 21 笔记） |

- 用 `with` 管理执行器，自动等待并释放资源。
- 按输入顺序要结果用 `map`，按完成顺序用 `as_completed`。
- 一定要取 `result()`，否则异常会被吞掉；`timeout` 只影响等待，不会终止任务。
