def part1(data: str):
    return sum(get_min_instruction_length(barcode) for barcode in data.splitlines())


def part2(data: str):
    return get_min_instruction_length("".join(data.splitlines()))


def get_min_instruction_length(barcode: str) -> int:
    return next(
        k
        for k in range(1, len(barcode) + 1)
        if all(len({c for c in barcode[idx::k] if c != "?"}) <= 1 for idx in range(k))
    )
