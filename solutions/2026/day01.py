from collections import Counter
from functools import reduce
from operator import mul


def part1(data: str):
    return reduce(mul, (int(x) for x, _ in Counter(data.splitlines()).most_common(3)))


def part2(data: str):
    return reduce(
        mul,
        (int(x) for x, _ in Counter(data.splitlines()).most_common()[: -3 - 1 : -1]),
    )
