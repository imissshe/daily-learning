"""
柱状图中最大的矩形 Largest Rectangle in Histogram (Day 26 · 2026-12-23)

题目（自己的话）：
给定一排紧挨着的柱子，heights[i] 是第 i 根柱子的高度，每根柱子宽度都是 1。
要在这张柱状图里画出一个"贴着底边"的矩形，矩形不能超出任何一根被它覆盖的柱子。
求这个矩形可能的最大面积。

例如 heights = [2,1,5,6,2,3] 时，答案是 10：
取高度为 5 和 6 的两根柱子，按较矮的 5 算，宽度 2，面积 10。

思路：
核心观察：对每一根柱子 i，如果"以它的高度作为矩形的高"，
那么矩形能向左、向右一直延伸，直到遇到第一根比它矮的柱子为止。
所以只要对每根柱子求出：
- left[i]  ：左边第一个比 heights[i] 矮的位置（没有就是 -1）
- right[i] ：右边第一个比 heights[i] 矮的位置（没有就是 n）
以 i 为高的最大面积 = heights[i] * (right[i] - left[i] - 1)，
所有柱子里取最大值即可。

写法一：单调栈（推荐）
- 维护一个"高度单调递增"的栈，栈里存下标。
- 当遇到一根比栈顶矮的柱子 i 时，栈顶 top 的"右边第一个更矮的柱子"就是 i，
  弹出 top 后，新的栈顶就是 top 的"左边第一个更矮的柱子"（栈本身递增保证了这一点）。
- 于是每根柱子在被弹出的那一刻，左右边界都确定了，可以立刻结算面积。
- 为了统一处理"栈被清空"和"遍历结束还剩元素"的情况，
  在末尾追加一个高度为 0 的哨兵，保证所有柱子最终都会被弹出。
- 相等高度：弹出与否都不影响最终最大值（相等的柱子会由相邻那根一起算进去），
  这里采用"遇到 <= 就弹出"，逻辑更简单。

写法二：左右边界数组（两次扫描）
- 从左到右扫一遍，用栈求每根柱子左边第一个更矮的位置；
- 从右到左扫一遍，求右边第一个更矮的位置；
- 再逐根结算。思路更直白，和单调栈本质相同。

对照：暴力法枚举每个区间 [l, r]，区间最小高度 × 宽度，O(n^2)，用来校验随机数据。

复杂度（n = 柱子数）：
- 单调栈：时间 O(n)（每根柱子最多进栈、出栈各一次），空间 O(n)
- 左右边界：时间 O(n)，空间 O(n)
- 暴力：时间 O(n^2)，空间 O(1)
"""
import random
from typing import List


def largest_rectangle_stack(heights: List[int]) -> int:
    """单调递增栈 + 末尾哨兵，O(n) 时间、O(n) 空间。"""
    stack: List[int] = []  # 存下标，对应高度单调递增
    best = 0
    # 末尾追加 0 作为哨兵，迫使栈中剩余柱子全部弹出结算
    for i, h in enumerate(heights + [0]):
        while stack and heights[stack[-1]] >= h:
            top = stack.pop()
            height = heights[top]
            # 弹出后的栈顶是左边第一个更矮的柱子；为空说明左边没有更矮的
            left = stack[-1] if stack else -1
            width = i - left - 1  # i 是右边第一个更矮的柱子
            best = max(best, height * width)
        stack.append(i)
    return best


def largest_rectangle_boundaries(heights: List[int]) -> int:
    """先求左右两侧第一个更矮的位置，再逐根结算，O(n) 时间、O(n) 空间。"""
    n = len(heights)
    left = [-1] * n
    right = [n] * n

    stack: List[int] = []
    for i in range(n):
        while stack and heights[stack[-1]] >= heights[i]:
            stack.pop()
        left[i] = stack[-1] if stack else -1
        stack.append(i)

    stack = []
    for i in range(n - 1, -1, -1):
        while stack and heights[stack[-1]] >= heights[i]:
            stack.pop()
        right[i] = stack[-1] if stack else n
        stack.append(i)

    return max(
        (heights[i] * (right[i] - left[i] - 1) for i in range(n)),
        default=0,
    )


def largest_rectangle_brute_force(heights: List[int]) -> int:
    """暴力对照：枚举所有区间，取区间最小值乘宽度，O(n^2)。"""
    n = len(heights)
    best = 0
    for l in range(n):
        low = heights[l]
        for r in range(l, n):
            low = min(low, heights[r])
            best = max(best, low * (r - l + 1))
    return best


largest_rectangle = largest_rectangle_stack


if __name__ == "__main__":
    solvers = [
        largest_rectangle_stack,
        largest_rectangle_boundaries,
        largest_rectangle_brute_force,
    ]

    cases = [
        # 1) 经典样例
        ([2, 1, 5, 6, 2, 3], 10),
        ([2, 4], 4),
        # 2) 边界：空、单根、高度为 0
        ([], 0),
        ([7], 7),
        ([0], 0),
        ([0, 0, 0], 0),
        # 3) 单调递增 / 单调递减
        ([1, 2, 3, 4, 5], 9),
        ([5, 4, 3, 2, 1], 9),
        # 4) 全部等高、含相等高度
        ([3, 3, 3], 9),
        ([2, 2, 1, 2, 2], 5),
        # 5) 中间有低谷 / 两侧高中间低
        ([6, 2, 5, 4, 5, 1, 6], 12),
        ([5, 1, 5], 5),
        ([4, 2, 0, 3, 2, 4, 3, 4], 10),
    ]
    for heights, expected in cases:
        for solve in solvers:
            assert solve(heights) == expected, (solve.__name__, heights, solve(heights))

    # 6) 随机数据：三种解法结果一致，且不小于最高的单根柱子
    rng = random.Random(20261223)
    for _ in range(500):
        heights = [rng.randint(0, 10) for _ in range(rng.randint(0, 40))]
        results = {solve(heights) for solve in solvers}
        assert len(results) == 1, (heights, results)
        if heights:
            assert results.pop() >= max(heights)

    print("all tests passed ✅")
