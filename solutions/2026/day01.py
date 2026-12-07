from collections import Counter
from math import prod


def part1(data: str):
    return prod((int(x) for x, _ in Counter(data.splitlines()).most_common(3)))


def part2(data: str):
    return prod(
        (int(x) for x, _ in Counter(data.splitlines()).most_common()[: -3 - 1 : -1])
    )
