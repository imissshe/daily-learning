# Python sqlite3 实战：参数化查询、事务、Row 工厂与内存库测试

> Day 23 · 2026-12-15 · 📝 笔记 Note
> 适用：Python 3.12+（3.12 起推荐用上下文管理器管理事务，见第 3 节）

## 1. 为什么用 sqlite3

- Python 标准库自带，无需安装服务；一个 `.db` 文件就是一个数据库，`":memory:"` 则是纯内存库，适合测试。
- 适合：本地工具的持久化、脚本缓存、小型应用、单元测试里替代真实数据库。
- 不适合：多机并发写入的高并发服务（那是 PostgreSQL / MySQL 的场景）。

## 2. 连接、建表、插入

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("""
    CREATE TABLE books (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        year INTEGER
    )
""")

books = [("深入理解计算机系统", "Randal Bryant", 2016),
         ("流畅的Python", "Luciano Ramalho", 2023),
         ("代码整洁之道", "Robert Martin", 2010)]

# ✅ 参数化查询：用 ? 占位，值单独传入，杜绝 SQL 注入
conn.executemany("INSERT INTO books (title, author, year) VALUES (?, ?, ?)", books)
conn.commit()

print(conn.execute("SELECT count(*) FROM books").fetchone()[0])   # 3
```

⚠️ 永远不要用字符串拼接 / f-string 把用户输入塞进 SQL：
`conn.execute(f"SELECT * FROM books WHERE author = '{name}'")` 既有注入风险，遇到引号还会直接报错。
（表名、列名不能用 `?` 占位，需要动态表名时只能从白名单里选。）

## 3. 事务：commit / rollback

从 Python 3.12 开始，推荐把连接当上下文管理器用：**正常退出自动 commit，抛异常自动 rollback**。

```python
try:
    with conn:   # 事务边界
        conn.execute("INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
                     ("临时书", "某人", 2020))
        raise RuntimeError("模拟中途出错")
except RuntimeError as e:
    print("rolled back:", e)

print(conn.execute("SELECT count(*) FROM books").fetchone()[0])   # 3，插入被回滚
```

注意：`with conn:` 只管事务，**不会关闭连接**；关闭要靠 `conn.close()` 或自己写 `contextlib.closing`。

## 4. 查询：fetchone / fetchall / 直接迭代游标

```python
cur = conn.execute("SELECT title, year FROM books WHERE year >= ? ORDER BY year", (2015,))
for title, year in cur:            # 游标本身可迭代，省内存
    print(year, title)
# 2016 深入理解计算机系统
# 2023 流畅的Python

row = conn.execute("SELECT * FROM books WHERE id = ?", (999,)).fetchone()
print(row)                          # None —— 查不到返回 None，不是空元组
```

## 5. Row 工厂：按列名取值

默认每行是元组，只能用下标。设置 `row_factory = sqlite3.Row` 后可以按列名访问，也支持 `dict(row)`。

```python
conn.row_factory = sqlite3.Row
row = conn.execute("SELECT * FROM books WHERE author = ?", ("Luciano Ramalho",)).fetchone()
print(row["title"], row["year"])    # 流畅的Python 2023
print(dict(row))                    # {'id': 2, 'title': '流畅的Python', 'author': 'Luciano Ramalho', 'year': 2023}
```

## 6. 命名占位符与批量更新

```python
conn.execute("UPDATE books SET year = :year WHERE title = :title",
             {"year": 2011, "title": "代码整洁之道"})
conn.commit()
print(conn.execute("SELECT year FROM books WHERE title = ?", ("代码整洁之道",)).fetchone()[0])  # 2011

# 查看表结构
cols = [r[1] for r in conn.execute("PRAGMA table_info(books)")]
print(cols)                         # ['id', 'title', 'author', 'year']
conn.close()
```

## 7. 常见坑速查

| 坑 | 现象 | 正确做法 |
|---|---|---|
| 拼接 SQL 字符串 | 注入风险、引号导致语法错误 | `?` 或 `:name` 参数化 |
| 单个值忘了写成元组 | `Incorrect number of bindings` 或按字符拆开 | `(value,)`，注意逗号 |
| 写入后忘了提交 | 换个连接查不到数据 | `conn.commit()` 或 `with conn:` |
| 多线程共用一个连接 | `ProgrammingError` | 每个线程各自建连接（默认 `check_same_thread=True`） |
| 以为 `with conn` 会关闭连接 | 连接泄漏 | 显式 `close()` 或 `closing(conn)` |
| 数据库文件被锁 | `database is locked` | 缩短事务、设置 `timeout`、开启 WAL：`PRAGMA journal_mode=WAL` |

## 8. 一句话总结

`sqlite3.connect` 建连接，SQL 一律参数化；写入放进 `with conn:` 让提交和回滚自动处理，查询用 `sqlite3.Row` 按列名取值，测试用 `":memory:"` 最省事。
