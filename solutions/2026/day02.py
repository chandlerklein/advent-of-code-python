COLORS: list[str] = ["r", "o", "y", "g", "b", "v"]


def part1(data: str):
    robot_idx = 0
    distance = 0

    for instruction in data.strip():
        while True:
            distance += 1
            robot_idx = (robot_idx + 1) % len(COLORS)
            if COLORS[robot_idx] == instruction:
                break

    return distance


def part2(data: str):
    return None
