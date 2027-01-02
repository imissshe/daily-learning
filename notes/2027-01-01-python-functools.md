# Python functools 实战：缓存、偏函数、装饰器元数据与单分派

> Day 29 · 2027-01-01 · 📝 笔记 Note
> 适用：Python 3.9+（`cache` 需要 3.9+，`cached_property` 需要 3.8+）

## 1. functools 解决什么问题

标准库 `functools` 提供一组“作用在函数上的函数”。日常最常用的是这几件：

- 记住函数算过的结果，避免重复计算；
- 固定一部分参数，得到一个更简单的新函数；
- 写装饰器时保留原函数的名字和文档；
- 按第一个参数的类型，把同名操作分派到不同实现。

它们都不引入第三方依赖，适合放进脚本和小型工具里。

## 2. `lru_cache`：给纯函数加缓存

`lru_cache` 按参数缓存返回值。参数必须可哈希，所以列表、字典不能直接当参数。`maxsize` 是最多保留多少条；满了以后丢掉最久没用的那条（LRU）。

```python
from functools import lru_cache

calls = {"n": 0}

@lru_cache(maxsize=128)
def fib(n: int) -> int:
    calls["n"] += 1
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

assert fib(10) == 55
assert fib(10) == 55  # 第二次直接命中缓存
info = fib.cache_info()
assert info.hits >= 1
assert info.misses == 11  # fib(0) 到 fib(10) 各算一次
assert calls["n"] == 11
print("lru_cache ok", info.hits, info.misses, fib(20))
```

没有缓存时，朴素递归的 `fib` 会指数级重复计算。加上缓存后，每个 `n` 只真正算一次。

几个细节：

- `fib.cache_clear()` 清空缓存，适合测试之间隔离状态。
- `maxsize=None` 表示不限制条数。Python 3.9 起也可以直接用 `@cache`，效果等同于不限大小的 `lru_cache`。
- 只给**纯函数**加缓存：同样的输入必须总是得到同样的输出。读文件、看当前时间、依赖可变全局状态的函数，缓存会返回过期结果。
- 缓存挂在函数对象上，进程退出就没了。它不是磁盘缓存，也不是跨进程共享的。

## 3. `partial`：先固定一部分参数

`partial(func, *args, **kwargs)` 返回一个新函数，调用时把预先给的参数补上。

```python
from functools import partial

def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(value, high))

clamp_percent = partial(clamp, low=0, high=100)
assert clamp_percent(120) == 100
assert clamp_percent(-3) == 0
assert clamp_percent(42) == 42

to_int_hex = partial(int, base=16)
assert to_int_hex("ff") == 255
assert to_int_hex("10") == 16
print("partial ok", clamp_percent(120), to_int_hex("ff"))
```

位置参数按从左到右固定，关键字参数按名字固定。上面 `clamp_percent` 用关键字固定了 `low` 和 `high`，所以调用时只传 `value`。

常见用途：给回调、`map`、线程池任务预先绑好配置，而不必再包一层 `lambda`。

## 4. `wraps`：装饰器不要丢掉原函数的身份

手写装饰器时，外层函数会替换掉原函数。不处理的话，`__name__`、`__doc__` 都会变成包装函数自己的，调试、文档和按名字查找都会对不上。

```python
from functools import wraps

def logged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        wrapper.calls += 1
        return result
    wrapper.calls = 0
    return wrapper

@logged
def add(a: int, b: int) -> int:
    """返回两数之和。"""
    return a + b

assert add(2, 3) == 5
assert add(4, 1) == 5
assert add.__name__ == "add"
assert add.__doc__ == "返回两数之和。"
assert add.calls == 2
assert add.__wrapped__(10, 1) == 11  # 仍能拿到原函数
print("wraps ok", add.__name__, add.calls)
```

`@wraps(func)` 会把原函数的 `__name__`、`__doc__`、`__module__`、`__qualname__`、`__annotations__` 复制到包装函数上，并设置 `__wrapped__` 指向原函数。自己写装饰器时，把它放在内层函数上即可。

## 5. `singledispatch`：按类型选择实现

同一个操作，对不同类型的输入写法不同时，可以用 `singledispatch` 注册多个实现，而不是写一长串 `isinstance`。分派只看**第一个位置参数**的类型。

```python
from functools import singledispatch

@singledispatch
def describe(value) -> str:
    return f"其他: {value!r}"

@describe.register
def _(value: int) -> str:
    return f"整数: {value}"

@describe.register
def _(value: list) -> str:
    return f"列表，长度 {len(value)}"

@describe.register(str)
def _(value: str) -> str:
    return f"字符串，长度 {len(value)}"

assert describe(3) == "整数: 3"
assert describe([1, 2]) == "列表，长度 2"
assert describe("hi") == "字符串，长度 2"
assert describe(1.5) == "其他: 1.5"
assert describe.dispatch(bool) is describe.dispatch(int)  # bool 是 int 的子类
print("singledispatch ok", describe(True))
```

注册函数如果写了类型注解，可以省略 `register(类型)` 里的参数。没有匹配到的类型走默认实现。子类会沿用父类的实现，所以上面的 `bool` 会走到 `int` 的分支。

## 6. `cached_property`：实例上只算一次的属性

`cached_property` 把方法变成属性，第一次访问时计算，之后把结果存在实例的 `__dict__` 里。

```python
from functools import cached_property

class Report:
    def __init__(self, rows: list[int]):
        self.rows = rows
        self.builds = 0

    @cached_property
    def total(self) -> int:
        self.builds += 1
        return sum(self.rows)

r = Report([1, 2, 3])
assert r.total == 6
assert r.total == 6
assert r.builds == 1

del r.total  # 删掉缓存后，下次访问会重新计算
r.rows = [10]
assert r.total == 10
assert r.builds == 2
print("cached_property ok", r.total, r.builds)
```

它适合“算一次比较贵、之后实例内容不再变”的属性。如果底层数据会改，要么不要缓存，要么像上面那样 `del` 掉再重算。实例如果用了 `__slots__` 且没有 `__dict__`，`cached_property` 不能用。

## 7. 常见坑

- `lru_cache` 的参数必须可哈希。想缓存列表时，先转成 `tuple`。
- 缓存装饰在实例方法上时，`self` 也是缓存键的一部分，实例一直被缓存引用，可能推迟回收。方法缓存更适合短生命周期对象，或改用 `cached_property`。
- `partial` 不会检查剩下的参数够不够，缺参要到真正调用时才报错。
- 装饰器忘了 `@wraps`，出问题时堆栈和日志里的函数名会对不上。
- `singledispatch` 不看关键字参数，也不看第二个及之后的位置参数。

## 8. 小结

| 需求 | 用法 |
|---|---|
| 纯函数重复计算 | `@lru_cache` 或 `@cache` |
| 固定部分参数 | `partial(func, ...)` |
| 装饰器保留原函数信息 | 内层函数加 `@wraps(func)` |
| 按第一个参数类型分支 | `@singledispatch` + `register` |
| 实例属性只计算一次 | `@cached_property` |

先确认函数是纯的、参数可哈希，再加缓存；写装饰器时顺手加上 `wraps`。这两条能避开 `functools` 里最常见的问题。
