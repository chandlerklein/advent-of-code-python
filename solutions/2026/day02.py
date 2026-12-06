COLORS: list[str] = ["r", "o", "y", "g", "b", "v"]


COLOR_SORT_ORDER: dict[str, int] = {
    "r": 0,
    "v": 1,
    "b": 2,
    "g": 3,
    "y": 4,
    "o": 5,
}


def part1(data: str):
    robot_idx, distance = 0, 0

    for instruction in data.strip():
        while True:
            distance += 1
            robot_idx: int = (robot_idx + 1) % len(COLORS)
            if COLORS[robot_idx] == instruction:
                break

    return distance


def part2(data: str):
    sorted_data: str = "".join(
        sorted(data.strip(), key=lambda color: COLOR_SORT_ORDER[color])
    )
    return part1(sorted_data)
