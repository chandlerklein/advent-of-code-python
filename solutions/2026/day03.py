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
            l = 1
            while True:
                if c + l >= n or r + l >= n:
                    break
                if (
                    mp[r][c + l] == TREE
                    and mp[r + l][c] == TREE
                    and mp[r + l][c + l] == TREE
                ):
                    count += 1
                l += 1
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
                for l in range(1, min(n - c, n - dr - r)):
                    if (
                        mp[r + dr][c + l] == TREE
                        and mp[r + l][c - dr] == TREE
                        and mp[r + dr + l][c + l - dr] == TREE
                    ):
                        count += 1
    return count
