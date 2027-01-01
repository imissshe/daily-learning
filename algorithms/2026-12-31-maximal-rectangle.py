"""
最大矩形 Maximal Rectangle (Day 28 · 2026-12-31)

题目（自己的话）：
给定一个只包含字符 '0' 和 '1' 的矩阵。
要在矩阵里找出一个矩形区域，区域内的格子必须全部是 '1'。
求这个矩形可能的最大面积（格子数）。

例如：
    1 0 1 0 0
    1 0 1 1 1
    1 1 1 1 1
    1 0 0 1 0
答案是 6：第 2、3 行里，从第 3 列到第 5 列的 2×3 区域全是 1。

思路：
这道题是上一道「柱状图中最大的矩形」的二维延伸。
把矩阵的每一行当作柱状图的"地面"：
对第 i 行的第 j 列，height[j] 表示从这一行往上连续有多少个 '1'。
于是第 i 行对应一根柱状图，柱子高度就是向上连续的 1 的个数。
以第 i 行为底边的最大全 1 矩形，就等于这根柱状图里的最大矩形。
对每一行都算一次，取最大值，就是整个矩阵的答案。

为什么这样不会漏：
任意一个全 1 矩形都有一条底边，落在某一行上。
以那一行为底时，矩形覆盖的每一列向上连续的 1，至少和矩形一样高，
所以它一定会被那一行的柱状图最大矩形覆盖到。

柱状图最大矩形（单调栈）：
- 维护高度单调递增的栈，栈里存下标。
- 遇到更矮的柱子时，栈顶柱子的右边界就是当前位置，
  弹出后的新栈顶是它左边第一个更矮的位置。
- 末尾追加高度 0 的哨兵，让剩余柱子全部出栈结算。

对照写法：高度 + 左右边界（动态规划）
- 逐行维护 height[j]、left[j]、right[j]。
- left[j] 是以当前行为底、第 j 列能向左延伸到的最左列；
  right[j] 是能向右延伸到的开区间右边界。
- 遇到 '0' 时高度清零，并重置当前连续 1 的左右边界。
- 面积 = height[j] * (right[j] - left[j])。
- 它不再对每一行重新跑单调栈，而是把上一行的边界信息继承下来。

暴力对照：
枚举矩形的上下边界，再在这两行之间统计每一列是否全为 1，
找出最长的连续全 1 列段，乘以行数。用来校验随机小矩阵。

复杂度（m 行、n 列）：
- 逐行柱状图 + 单调栈：时间 O(m * n)，空间 O(n)
- 高度 + 左右边界：时间 O(m * n)，空间 O(n)
- 暴力：时间 O(m^2 * n)，空间 O(n)
"""
import random
from typing import List, Sequence


def largest_rectangle_histogram(heights: List[int]) -> int:
    """柱状图最大矩形：单调递增栈 + 末尾哨兵。"""
    stack: List[int] = []
    best = 0
    extended = heights + [0]
    for i, h in enumerate(extended):
        while stack and heights[stack[-1]] >= h:
            top = stack.pop()
            left = stack[-1] if stack else -1
            best = max(best, heights[top] * (i - left - 1))
        stack.append(i)
    return best


def maximal_rectangle_histogram(matrix: Sequence[Sequence[str]]) -> int:
    """逐行把向上连续的 1 看成柱状图，再求柱状图最大矩形。"""
    if not matrix or not matrix[0]:
        return 0
    cols = len(matrix[0])
    heights = [0] * cols
    best = 0
    for row in matrix:
        for j in range(cols):
            heights[j] = heights[j] + 1 if row[j] == "1" else 0
        best = max(best, largest_rectangle_histogram(heights))
    return best


def maximal_rectangle_dp(matrix: Sequence[Sequence[str]]) -> int:
    """逐行维护高度，以及这一列能向左、向右延伸的边界。"""
    if not matrix or not matrix[0]:
        return 0
    cols = len(matrix[0])
    height = [0] * cols
    left = [0] * cols
    right = [cols] * cols
    best = 0
    for row in matrix:
        cur_left = 0
        for j in range(cols):
            if row[j] == "1":
                height[j] += 1
                left[j] = max(left[j], cur_left)
            else:
                height[j] = 0
                left[j] = 0
                cur_left = j + 1

        cur_right = cols
        for j in range(cols - 1, -1, -1):
            if row[j] == "1":
                right[j] = min(right[j], cur_right)
            else:
                right[j] = cols
                cur_right = j

        for j in range(cols):
            best = max(best, height[j] * (right[j] - left[j]))
    return best


def maximal_rectangle_brute_force(matrix: Sequence[Sequence[str]]) -> int:
    """暴力对照：枚举上下边界，再找中间最长的全 1 列段。"""
    if not matrix or not matrix[0]:
        return 0
    rows, cols = len(matrix), len(matrix[0])
    best = 0
    for top in range(rows):
        full = [True] * cols
        for bottom in range(top, rows):
            for j in range(cols):
                if matrix[bottom][j] != "1":
                    full[j] = False
            run = 0
            width = 0
            for j in range(cols):
                if full[j]:
                    run += 1
                    width = max(width, run)
                else:
                    run = 0
            best = max(best, width * (bottom - top + 1))
    return best


maximal_rectangle = maximal_rectangle_histogram


if __name__ == "__main__":
    solvers = [
        maximal_rectangle_histogram,
        maximal_rectangle_dp,
        maximal_rectangle_brute_force,
    ]

    cases = [
        # 1) 经典样例
        (
            [
                "10100",
                "10111",
                "11111",
                "10010",
            ],
            6,
        ),
        (["0"], 0),
        (["1"], 1),
        # 2) 空矩阵
        ([], 0),
        ([""], 0),
        # 3) 全 0 / 全 1
        (["000", "000"], 0),
        (["111", "111"], 6),
        # 4) 单行、单列
        (["10110111"], 3),
        (["1", "1", "0", "1"], 2),
        # 5) 被 0 隔开的块
        (
            [
                "1100",
                "1100",
                "0011",
                "0011",
            ],
            4,
        ),
        # 6) 竖条比横条更大
        (
            [
                "0110",
                "0110",
                "0110",
                "0000",
            ],
            6,
        ),
        # 7) 阶梯形
        (
            [
                "1110",
                "1100",
                "1000",
                "0000",
            ],
            4,
        ),
    ]

    for matrix, expected in cases:
        for solve in solvers:
            got = solve(matrix)
            assert got == expected, (solve.__name__, matrix, got, expected)

    # 8) 随机小矩阵：三种解法结果一致
    rng = random.Random(20261231)
    for _ in range(400):
        rows = rng.randint(0, 6)
        cols = rng.randint(0, 6)
        matrix = [
            "".join(rng.choice("01") for _ in range(cols))
            for _ in range(rows)
        ]
        results = {solve(matrix) for solve in solvers}
        assert len(results) == 1, (matrix, results)

    print("all tests passed ✅")
