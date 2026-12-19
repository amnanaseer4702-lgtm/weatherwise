"""
OPTION 2 - DSA Implementation
-----------------------------
Lists, Dictionaries, Searching, Sorting, Stack, Queue, Priority Queue
and temperature statistics - all written manually in Python.
"""

import heapq
from collections import deque


# ---------------------------------------------------------------
# SORTING - Bubble Sort
# ---------------------------------------------------------------
def bubble_sort(records, key, descending=False):
    """Sort a list of dictionaries by 'key' using Bubble Sort."""
    data = [r for r in records if r.get(key) is not None]
    n = len(data)

    for i in range(n - 1):
        swapped = False

        for j in range(n - i - 1):
            left = data[j][key]
            right = data[j + 1][key]

            wrong_order = left < right if descending else left > right

            if wrong_order:
                data[j], data[j + 1] = data[j + 1], data[j]
                swapped = True

        if not swapped:      # list is already sorted
            break

    return data


# ---------------------------------------------------------------
# SEARCHING - Linear Search and Binary Search
# ---------------------------------------------------------------
def linear_search_by_date(records, date):
    """Check records one by one. Returns the record or None."""
    for record in records:
        if record["date"] == date:
            return record
    return None


def binary_search_by_date(records, date):
    """
    Binary search. Records must be sorted by date (oldest first).
    Forecast data is already in this order.
    """
    low = 0
    high = len(records) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_date = records[mid]["date"]

        if mid_date == date:
            return records[mid]
        elif mid_date < date:
            low = mid + 1
        else:
            high = mid - 1

    return None


def hottest_day(records):
    valid = [r for r in records if r["max"] is not None]
    return max(valid, key=lambda r: r["max"]) if valid else None


def coldest_day(records):
    valid = [r for r in records if r["min"] is not None]
    return min(valid, key=lambda r: r["min"]) if valid else None


# ---------------------------------------------------------------
# STACK (LIFO) - e.g. recent city searches
# ---------------------------------------------------------------
class Stack:
    def __init__(self):
        self._items = []

    def push(self, item):
        self._items.append(item)

    def pop(self):
        return self._items.pop() if self._items else None

    def peek(self):
        return self._items[-1] if self._items else None

    def is_empty(self):
        return len(self._items) == 0

    def size(self):
        return len(self._items)

    def items(self):
        """Newest first."""
        return list(reversed(self._items))


# ---------------------------------------------------------------
# QUEUE (FIFO) - e.g. forecast days waiting to be processed
# ---------------------------------------------------------------
class Queue:
    def __init__(self):
        self._items = deque()

    def enqueue(self, item):
        self._items.append(item)

    def dequeue(self):
        return self._items.popleft() if self._items else None

    def front(self):
        return self._items[0] if self._items else None

    def is_empty(self):
        return len(self._items) == 0

    def size(self):
        return len(self._items)

    def items(self):
        return list(self._items)


# ---------------------------------------------------------------
# PRIORITY QUEUE (min-heap) - e.g. weather alerts, most severe first
# Lower number = higher priority
# ---------------------------------------------------------------
class PriorityQueue:
    def __init__(self):
        self._heap = []
        self._counter = 0    # keeps insertion order for equal priorities

    def push(self, priority, item):
        heapq.heappush(self._heap, (priority, self._counter, item))
        self._counter += 1

    def pop(self):
        if not self._heap:
            return None
        return heapq.heappop(self._heap)[2]

    def is_empty(self):
        return len(self._heap) == 0

    def size(self):
        return len(self._heap)


# ---------------------------------------------------------------
# STATISTICS
# ---------------------------------------------------------------
def calculate_statistics(values):
    """Returns count, mean, median, min, max, range, variance, std_dev."""
    data = [v for v in values if v is not None]

    if not data:
        return None

    n = len(data)
    mean = sum(data) / n

    ordered = bubble_sort([{"v": v} for v in data], "v")
    ordered = [item["v"] for item in ordered]

    if n % 2 == 1:
        median = ordered[n // 2]
    else:
        median = (ordered[n // 2 - 1] + ordered[n // 2]) / 2

    variance = sum((v - mean) ** 2 for v in data) / n

    return {
        "count": n,
        "mean": round(mean, 2),
        "median": round(median, 2),
        "min": round(min(data), 2),
        "max": round(max(data), 2),
        "range": round(max(data) - min(data), 2),
        "variance": round(variance, 2),
        "std_dev": round(variance ** 0.5, 2)
    }


def temperature_statistics(records):
    """Statistics for daily maximum and minimum temperatures."""
    return {
        "Maximum temperature": calculate_statistics([r["max"] for r in records]),
        "Minimum temperature": calculate_statistics([r["min"] for r in records])
    }


if __name__ == "__main__":
    sample = [
        {"date": "2026-12-20", "max": 17.8, "min": 10.5},
        {"date": "2026-12-21", "max": 15.2, "min": 9.1},
        {"date": "2026-12-22", "max": 19.4, "min": 11.0},
    ]

    print("Sorted (high to low):", [r["max"] for r in bubble_sort(sample, "max", True)])
    print("Binary search:", binary_search_by_date(sample, "2026-12-21"))
    print("Statistics:", temperature_statistics(sample))
