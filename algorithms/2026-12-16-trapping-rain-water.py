"""
接雨水 Trapping Rain Water (Day 24 · 2026-12-16)

题目（自己的话）：
给定一排宽度为 1 的柱子，height[i] 表示第 i 根柱子的高度。
下雨之后，柱子之间的凹槽里能存住水。
求这排柱子总共能接住多少单位的雨水。

例如 height = [0,1,0,2,1,0,1,3,2,1,2,1] 能接住 6。

思路：
一个位置 i 能存的水，取决于它左边最高柱子 left_max 和右边最高柱子 right_max
中较矮的那一个：water[i] = max(0, min(left_max, right_max) - height[i])。
水的高度被两侧"短板"限制，就像木桶效应。

写法一：双指针（推荐，空间 O(1)）
- left、right 分别从两端向中间移动，同时维护 left_max 和 right_max。
- 如果 left_max < right_max，说明 left 位置的水位由 left_max 决定
  （右边一定存在一根不低于 right_max 的柱子，比 left_max 高），
  于是可以安全地结算 left 位置，再左指针右移。
- 反之结算 right 位置。
- 关键点：每次移动时，较矮一侧的"短板"是已知的，所以不需要提前算好全部前缀/后缀最大值。

写法二：单调栈（按"层"横向计算）
- 维护一个高度单调递减的栈（存下标）。
- 遇到比栈顶更高的柱子时，栈顶就是凹槽的底部 bottom，
  弹出后新的栈顶是左边界，当前柱子是右边界；
  这一层水的高度 = min(height[left], height[right]) - height[bottom]，
  宽度 = right - left - 1。
- 这是"横向"按行累加，和双指针"纵向"按列累加思路互补。

对照：暴力法对每个位置分别向左、向右扫描求最大值，O(n^2)，用来校验随机数据。

复杂度（n = 柱子数）：
- 双指针：时间 O(n)，空间 O(1)
- 单调栈：时间 O(n)（每个下标最多进出栈一次），空间 O(n)
- 暴力：时间 O(n^2)，空间 O(1)
"""
import random
from typing import List


def trap_two_pointers(height: List[int]) -> int:
    """双指针：纵向按列累加，O(n) 时间、O(1) 空间。"""
    left, right = 0, len(height) - 1
    left_max = right_max = 0
    water = 0
    while left < right:
        if height[left] < height[right]:
            # 右侧存在 >= height[right] > height[left] 的柱子，left 的水位由 left_max 决定
            left_max = max(left_max, height[left])
            water += left_max - height[left]
            left += 1
        else:
            right_max = max(right_max, height[right])
            water += right_max - height[right]
            right -= 1
    return water


def trap_monotonic_stack(height: List[int]) -> int:
    """单调递减栈：横向按层累加，O(n) 时间、O(n) 空间。"""
    stack: List[int] = []  # 存下标，对应高度单调递减
    water = 0
    for i, h in enumerate(height):
        while stack and h > height[stack[-1]]:
            bottom = stack.pop()
            if not stack:
                break  # 左边没有边界，存不住水
            left = stack[-1]
            width = i - left - 1
            depth = min(height[left], h) - height[bottom]
            water += width * depth
        stack.append(i)
    return water


def trap_brute_force(height: List[int]) -> int:
    """暴力对照：每个位置向两侧扫描最大值，O(n^2)。"""
    water = 0
    n = len(height)
    for i in range(n):
        left_max = max(height[: i + 1])
        right_max = max(height[i:])
        water += min(left_max, right_max) - height[i]
    return water


trap = trap_two_pointers


if __name__ == "__main__":
    solvers = [trap_two_pointers, trap_monotonic_stack, trap_brute_force]

    # 1) 经典样例
    cases = [
        ([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1], 6),
        ([4, 2, 0, 3, 2, 5], 9),
        # 2) 边界：空、单根、两根、全部等高
        ([], 0),
        ([5], 0),
        ([3, 2], 0),
        ([2, 2, 2], 0),
        # 3) 单调递增 / 单调递减都存不住水
        ([1, 2, 3, 4], 0),
        ([4, 3, 2, 1], 0),
        # 4) V 形、阶梯形凹槽、带平台
        ([3, 0, 3], 3),
        ([5, 4, 1, 2], 1),
        ([3, 1, 1, 1, 3], 6),
        ([0, 0, 0], 0),
    ]
    for heights, expected in cases:
        for solve in solvers:
            assert solve(heights) == expected, (solve.__name__, heights)

    # 5) 随机数据：三种解法结果一致，且结果非负
    rng = random.Random(20261216)
    for _ in range(500):
        heights = [rng.randint(0, 8) for _ in range(rng.randint(0, 30))]
        results = {solve(heights) for solve in solvers}
        assert len(results) == 1, (heights, results)
        assert results.pop() >= 0

    print("all tests passed ✅")
