GROUND = "."
TREE = "#"


def part1(data: str):
    count = 0

    mp: list[str] = data.strip().splitlines()
    n: int = len(mp)

    for r in range(n - 1):
        for c in range(n - 1):
            if mp[r][c] == GROUND:
                continue
            length = 1
            while True:
                if c + length >= n or r + length >= n:
                    break
                if (
                    mp[r][c + length] == TREE
                    and mp[r + length][c] == TREE
                    and mp[r + length][c + length] == TREE
                ):
                    count += 1
                length += 1
    return count


def part2(data: str):
    count = 0

    mp: list[str] = data.strip().splitlines()
    n: int = len(mp)

    for r in range(n - 1):
        for c in range(n - 1):
            if mp[r][c] == GROUND:
                continue
            for dr in range(c + 1):
                for dc in range(1, min(n - c, n - dr - r)):
                    if (
                        mp[r + dr][c + dc] == TREE
                        and mp[r + dc][c - dr] == TREE
                        and mp[r + dr + dc][c + dc - dr] == TREE
                    ):
                        count += 1
    return count
