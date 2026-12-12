"""CSV 概览工具：输出行列信息与每列基础统计，仅使用标准库。"""

import csv
import sys
from collections import Counter
from pathlib import Path


def to_number(text):
    try:
        return float(text.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


def summarize(path, top_n=3):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    if not rows:
        print("文件为空")
        return

    header = rows[0]
    data = [r for r in rows[1:] if any(cell.strip() for cell in r)]

    print(f"文件: {path.name}")
    print(f"列数: {len(header)}  有效数据行: {len(data)}")
    print("-" * 60)

    for i, name in enumerate(header):
        column = [r[i].strip() for r in data if i < len(r)]
        values = [v for v in column if v]
        numbers = [n for n in (to_number(v) for v in values) if n is not None]

        title = name or "(未命名)"
        print(f"[{i + 1}] {title}  非空 {len(values)}/{len(column)}")

        if values and len(numbers) == len(values):
            avg = sum(numbers) / len(numbers)
            print(f"    数值列  平均 {avg:.2f}  最小 {min(numbers):.2f}  最大 {max(numbers):.2f}")
        elif values:
            counter = Counter(values)
            top = "，".join(f"{k}({v})" for k, v in counter.most_common(top_n))
            print(f"    文本列  唯一值 {len(counter)}  高频: {top}")
        else:
            print("    空列")

    print("-" * 60)


def main():
    if len(sys.argv) != 2:
        print("用法: python csv_summary.py <文件.csv>")
        return 1

    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"找不到文件: {path}")
        return 1

    summarize(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
