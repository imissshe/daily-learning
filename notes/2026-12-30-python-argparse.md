# Python argparse 实战：命令行参数、子命令与互斥选项

> Day 27 · 2026-12-30 · 📝 笔记 Note
> 适用：Python 3.9+

## 1. 为什么用 argparse

脚本一旦要被反复调用，把路径、开关写死在代码里就会很难复用。`argparse` 是标准库里的命令行解析器，负责：

- 把 `sys.argv` 解析成带类型的属性；
- 自动生成 `--help` 和用法说明；
- 在参数缺失、类型不对、取值不在允许范围时给出明确错误，并以退出码 2 结束。

比手写 `sys.argv` 判断更稳，也比第三方库少一个依赖。

## 2. 位置参数与可选参数

- **位置参数**：按顺序出现，通常是必填的，例如输入文件。
- **可选参数**：以 `-` 或 `--` 开头，例如 `--limit 5`。不写时使用 `default`。

```python
import argparse

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="wordcount",
        description="统计文本里的词数",
    )
    p.add_argument("path", help="要统计的文件路径")
    p.add_argument("-n", "--limit", type=int, default=10, help="最多显示多少个高频词")
    p.add_argument("-v", "--verbose", action="store_true", help="打印额外信息")
    return p

args = build_parser().parse_args(["notes.txt", "-n", "3", "--verbose"])
assert args.path == "notes.txt"
assert args.limit == 3
assert args.verbose is True

defaults = build_parser().parse_args(["notes.txt"])
assert defaults.limit == 10
assert defaults.verbose is False
print("positional/optional ok", args.limit, defaults.limit)
```

`action="store_true"` 表示：出现这个开关就为 `True`，否则为 `False`，它本身不接收值。

`type=int` 会在解析时转换。传入 `--limit abc` 会失败，而不是把字符串悄悄留下来。

## 3. choices、必填可选参数、计数开关

```python
import argparse

p = argparse.ArgumentParser(prog="report")
p.add_argument("--format", choices=("text", "json", "csv"), default="text")
p.add_argument("--output", required=True, help="输出文件，必须提供")
p.add_argument("-q", "--quiet", action="count", default=0, help="可重复，次数越多越安静")

ok = p.parse_args(["--format", "json", "--output", "out.json", "-qq"])
assert ok.format == "json"
assert ok.output == "out.json"
assert ok.quiet == 2

try:
    p.parse_args(["--format", "xml", "--output", "out.xml"])
    raise AssertionError("非法 choices 应当失败")
except SystemExit as e:
    assert e.code == 2

try:
    p.parse_args(["--format", "text"])
    raise AssertionError("缺少 --output 应当失败")
except SystemExit as e:
    assert e.code == 2

print("choices/required/count ok")
```

`choices` 把合法取值限制在一个集合里。`required=True` 用在可选参数上，表示这个 `--output` 虽然带横线，但调用时不能省略。

## 4. 互斥选项

有些开关不能同时出现，例如既要详细输出又要安静模式。用互斥组，同时给出时直接报错。

```python
import argparse

p = argparse.ArgumentParser(prog="sync")
group = p.add_mutually_exclusive_group()
group.add_argument("--verbose", action="store_true")
group.add_argument("--quiet", action="store_true")

a = p.parse_args(["--quiet"])
assert a.quiet is True and a.verbose is False

try:
    p.parse_args(["--verbose", "--quiet"])
    raise AssertionError("互斥选项同时出现应当失败")
except SystemExit as e:
    assert e.code == 2

print("mutex ok")
```

## 5. 子命令

像 `git commit`、`git status` 这样，一个程序有多个动作时，用子命令比堆一堆互相冲突的开关更清楚。

```python
import argparse

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="notes")
    sub = p.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="新增一条笔记")
    add.add_argument("title")
    add.add_argument("--tag", action="append", default=[], help="可重复指定多个标签")

    ls = sub.add_parser("list", help="列出笔记")
    ls.add_argument("--tag", default=None)
    return p

added = build_parser().parse_args(["add", "argparse", "--tag", "python", "--tag", "cli"])
assert added.command == "add"
assert added.title == "argparse"
assert added.tag == ["python", "cli"]

listed = build_parser().parse_args(["list", "--tag", "python"])
assert listed.command == "list"
assert listed.tag == "python"

try:
    build_parser().parse_args([])
    raise AssertionError("缺少子命令应当失败")
except SystemExit as e:
    assert e.code == 2

print("subcommands ok", added.tag)
```

`action="append"` 让同一个选项可以出现多次，结果收进列表。`dest="command"` 用来判断用户选了哪个子命令。`required=True` 的子命令需要 Python 3.7+。

## 6. 从文件读默认参数

参数很多、又经常重复时，可以允许 `@args.txt` 从文件展开。

```python
import argparse
from pathlib import Path
import tempfile

p = argparse.ArgumentParser(prog="batch", fromfile_prefix_chars="@")
p.add_argument("--name", required=True)
p.add_argument("--times", type=int, default=1)

with tempfile.TemporaryDirectory() as d:
    cfg = Path(d) / "args.txt"
    cfg.write_text("--name\nchuan\n--times\n4\n", encoding="utf-8")
    args = p.parse_args([f"@{cfg}"])
    assert args.name == "chuan"
    assert args.times == 4

print("fromfile ok", args.name, args.times)
```

文件里通常一行一个参数。命令行上后写的同名参数会覆盖文件里的值。

## 7. 常见坑

- 不要用 `parse_args()` 之后再手动拆字符串；类型、默认值和校验应交给 `add_argument`。
- 布尔开关不要写成 `type=bool`。`bool("False")` 是 `True`，因为非空字符串都为真。开关用 `store_true` / `store_false`。
- 在测试里调用 `parse_args([...])`，显式传入参数列表，不要依赖真实的 `sys.argv`。
- 解析失败时 `argparse` 会调用 `sys.exit(2)`。库代码如果要捕获它，接 `SystemExit`，不要接普通异常。
- 帮助文本用 `help=` 写清楚单位和默认值，`--help` 就是给别人看的说明书。

## 8. 小结

| 需求 | 写法 |
|---|---|
| 必填的输入 | 位置参数 `add_argument("path")` |
| 可省略的开关或数值 | `--limit`，配合 `default` |
| 出现即为真的开关 | `action="store_true"` |
| 限制取值 | `choices=(...)` |
| 可重复的选项 | `action="append"` 或 `action="count"` |
| 两个开关不能同时用 | `add_mutually_exclusive_group()` |
| 一个程序多个动作 | `add_subparsers()` |

先把参数定义成解析器，再在业务逻辑里只使用解析后的属性，命令行脚本会更容易测试，也更容易给别人用。
