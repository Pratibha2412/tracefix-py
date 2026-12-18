def get_item(items, index, default=None):
    if index < 0 or index >= len(items):
        return default
    return items[index]


def divide_numbers(a, b):
    if b == 0:
        raise ValueError("Cannot divide by zero.")
    return a / b


if __name__ == "__main__":
    nums = [10, 20, 30]
    print(get_item(nums, 5, default="Index out of range"))
    try:
        print(divide_numbers(10, 0))
    except ValueError as exc:
        print(exc)