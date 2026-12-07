WILDCARD: set[str] = {"?"}


def part1(data: str):
    return sum(get_min_instruction_length(barcode) for barcode in data.splitlines())


def part2(data: str):
    return get_min_instruction_length("".join(data.splitlines()))


def get_min_instruction_length(barcode: str) -> int:
    for k in range(1, len(barcode) + 1):
        if all(len(set(barcode[idx::k]) - WILDCARD) <= 1 for idx in range(k)):
            return k
    raise AssertionError("unreachable")
