"""Reducer for the dataset statistics job.

Input arrives sorted by key. Keys starting with "max|" keep the largest value,
all other keys are summed.
"""
import sys


def main():
    current, total = None, 0
    for line in sys.stdin:
        key, value = line.rstrip("\n").split("\t", 1)
        value = int(value)
        if key != current:
            if current is not None:
                print(f"{current}\t{total}")
            current, total = key, value
        elif key.startswith("max|"):
            total = max(total, value)
        else:
            total += value
    if current is not None:
        print(f"{current}\t{total}")


if __name__ == "__main__":
    main()
