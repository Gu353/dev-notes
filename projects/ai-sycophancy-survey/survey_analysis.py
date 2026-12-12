"""大学生对 AI「全盘肯定」的感知与应对策略调查 —— 数据解析与指标计算。

原始数据为问卷星导出的「题目 × 选项」汇总表（非逐份答卷），
本脚本将其还原为整洁数据，计算核心指标并出图。

用法:
    python survey_analysis.py --input 原始问卷数据.xlsx --out output
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

COLORS = ["#2F6FED", "#4C9F70", "#E8A33D", "#D9534F", "#7A6FBE", "#8C8C8C"]


def load_tidy(path: Path) -> tuple[pd.DataFrame, pd.Series]:
    """还原整洁数据：每行一个「题目-选项」，并返回每题有效样本量。"""
    raw = pd.read_excel(path, sheet_name="问卷数据", header=None)
    body = raw.iloc[3:].copy()
    body.columns = ["part", "qno", "question", "qtype", "option", "count", "ratio"]
    body[["part", "qno", "question", "qtype"]] = body[["part", "qno", "question", "qtype"]].ffill()

    meta = (
        body[body["option"] == "本题有效填写人次"]
        .set_index("qno")["count"]
        .astype(int)
    )

    items = body[
        body["option"].notna()
        & (body["option"] != "本题有效填写人次")
        & body["qno"].notna()
    ].copy()
    items["count"] = pd.to_numeric(items["count"], errors="coerce").fillna(0).astype(int)
    items["ratio"] = pd.to_numeric(items["ratio"], errors="coerce")

    items["option_clean"] = items["option"].str.replace(r"^[A-Z]\.", "", regex=True).str.strip()
    items["option_clean"] = items["option_clean"].str.replace(r"\[详情\]$", "", regex=True).str.strip()

    return items, meta


def likert_mean(group: pd.DataFrame) -> tuple[float, int]:
    """按选项出现顺序映射 1–5 分并计算加权均分。"""
    weights = range(1, len(group) + 1)
    total = sum(r.count * w for r, w in zip(group.itertuples(), weights))
    n = group["count"].sum()
    return (total / n if n else float("nan")), int(n)


def pick(items: pd.DataFrame, qno: str, labels: list[str]) -> float:
    """按选项文字前缀取占比之和。"""
    g = items[items["qno"] == qno]
    mask = g["option_clean"].apply(lambda x: any(x.startswith(lb) for lb in labels))
    return float(g[mask]["ratio"].sum())


def bar_chart(
    series: pd.Series,
    title: str,
    xlabel: str,
    path: Path,
    horizontal: bool = True,
    sort: bool = True,
) -> None:
    """统一的条形图样式：无边框、带数值标签。

    有序选项（如「从不→几乎总是」）需传 sort=False，保持原始顺序。
    """
    data = series.sort_values() if sort else series[::-1]
    fig, ax = plt.subplots(figsize=(8, 0.55 * len(data) + 1.6))
    if horizontal:
        bars = ax.barh(data.index, data.values, color=COLORS[0], height=0.62)
        ax.set_xlabel(xlabel)
        ax.bar_label(bars, labels=[f"{v:.1f}%" for v in data.values], padding=4, fontsize=9)
        ax.set_xlim(0, max(data.values) * 1.18)
    else:
        bars = ax.bar(data.index, data.values, color=COLORS[0], width=0.6)
        ax.set_ylabel(xlabel)
        ax.bar_label(bars, labels=[f"{v:.1f}%" for v in data.values], padding=4, fontsize=9)
        ax.set_ylim(0, max(data.values) * 1.18)
    ax.set_title(title, fontsize=13, pad=12, loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x" if horizontal else "y", color="#E5E7EB", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 全盘肯定调查：数据解析与指标计算")
    parser.add_argument("--input", required=True, type=Path, help="问卷星导出的 xlsx 路径")
    parser.add_argument("--out", default=Path("output"), type=Path, help="输出目录")
    args = parser.parse_args()

    out_dir = args.out
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    items, meta = load_tidy(args.input)
    items.to_csv(out_dir / "tidy_survey.csv", index=False, encoding="utf-8-sig")

    total_n = int(meta.iloc[0])
    high_freq = pick(items, "第3题", ["几乎每天", "每周3-5次"])
    study_use = pick(items, "第4题", ["学习作业"])
    verify_use = pick(items, "第5题", ["核验关键信息"])
    met_any = 1 - pick(items, "第6题", ["从不"])
    met_often = pick(items, "第6题", ["经常", "几乎总是"])
    feel_good = pick(items, "第8题", ["比较受用"])
    feel_neutral = pick(items, "第8题", ["中性"])
    feel_bad = pick(items, "第8题", ["有点不舒服", "明显不舒服"])
    check_often = pick(items, "第16题", ["有时", "经常", "几乎总是"])
    trust_verify = pick(items, "第19题", ["比较信任，但会核实"])

    q9_mean, q9_n = likert_mean(items[items["qno"] == "第9题"])
    q10_mean, _ = likert_mean(items[items["qno"] == "第10题"])
    q13_mean, _ = likert_mean(items[items["qno"] == "第13题"])
    attention_pass = pick(items, "第10题", ["比较同意"])

    # 图 1：样本结构
    grade = items[items["qno"] == "第1题"].set_index("option_clean")["ratio"] * 100
    major = items[items["qno"] == "第2题"].set_index("option_clean")["ratio"] * 100
    bar_chart(grade, "图1  样本年级分布（N=212）", "占比（%）", fig_dir / "fig1_grade.png", sort=False)
    bar_chart(
        major.sort_values(ascending=False).head(6),
        "图2  学科大类分布（前 6 位，N=212）",
        "占比（%）",
        fig_dir / "fig2_major.png",
    )

    # 图 3–5：使用频率、遭遇率、感受
    freq = items[items["qno"] == "第3题"].set_index("option_clean")["ratio"] * 100
    bar_chart(freq, "图3  AI 工具使用频率（N=212）", "占比（%）", fig_dir / "fig3_usage.png", sort=False)

    met = items[items["qno"] == "第6题"].set_index("option_clean")["ratio"] * 100
    order = ["从不", "很少", "有时", "经常", "几乎总是"]
    bar_chart(
        met.reindex([o for o in order if o in met.index]),
        "图4  是否遇到过 AI「全盘肯定」（N=206）",
        "占比（%）",
        fig_dir / "fig4_met.png",
        sort=False,
    )

    feel = items[items["qno"] == "第8题"].set_index("option_clean")["ratio"] * 100
    bar_chart(feel, "图5  被「全盘肯定」时的总体感受（N=190）", "占比（%）", fig_dir / "fig5_feel.png", sort=False)

    # 图 6：李克特量表均分
    likert = pd.Series({
        "AI 会直接指出我想法中的问题": q9_mean,
        "现实中很少有人这样肯定我": q13_mean,
        "注意力检测题（基准 3.0）": q10_mean,
    })
    fig, ax = plt.subplots(figsize=(8, 3.6))
    colors = [COLORS[0], COLORS[0], COLORS[5]]
    bars = ax.barh(likert.index[::-1], likert.values[::-1], color=colors[::-1], height=0.55)
    ax.axvline(3, color="#9CA3AF", linestyle="--", linewidth=1)
    ax.set_xlim(1, 5)
    ax.set_xlabel("加权均分（1 = 完全不符合，5 = 完全符合）")
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in likert.values[::-1]], padding=5, fontsize=9)
    ax.set_title("图6  量表题加权均分", fontsize=13, pad=12, loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig6_likert.png", dpi=150, facecolor="white")
    plt.close(fig)

    # 图 7：判断「拍马屁」的线索（多选，按选择比例）
    cues = items[items["qno"] == "第7题"].set_index("option_clean")["ratio"] * 100
    cues = cues.drop(labels=[c for c in cues.index if c.startswith("以上都没有")], errors="ignore")
    bar_chart(cues, "图7  判断 AI 过度迎合的线索（多选，N=190）", "选择比例（%）", fig_dir / "fig7_cues.png")

    summary = f"""# 分析结果摘要

样本总量 **{total_n}** 人（部分题目因跳答或未作答，有效样本为 206 / 190 / 182 人）。

## 一、样本结构

- 大一学生占比 **{grade.iloc[0]:.2f}%**，大二 {grade.get('大二', 0):.2f}%
- 工科占比 **{major.get('工学', float('nan')):.2f}%**，为最大群体

## 二、使用行为

- 高频使用（几乎每天 + 每周 3–5 次）合计 **{high_freq * 100:.2f}%**
- 主要用途为「学习作业与知识答疑」，选择率 **{study_use * 100:.2f}%**
- 对 AI 生成内容「核验关键信息后使用」占 **{verify_use * 100:.2f}%**

## 三、「全盘肯定」的感知

- 至少偶尔遇到过「全盘肯定」的比例 **{met_any * 100:.2f}%**
- 「经常」及以上 **{met_often * 100:.2f}%**
- 感受：受用 {feel_good * 100:.2f}%｜中性 {feel_neutral * 100:.2f}%｜不适 {feel_bad * 100:.2f}%

## 四、量表题均分（1–5 分）

| 题项 | 均分 | 样本 |
| --- | --- | --- |
| AI 会直接指出我想法中的问题 | {q9_mean:.2f} | {q9_n} |
| 现实中很少有人这样肯定我 | {q13_mean:.2f} | 206 |

> 说明：第一项低于 3 分，说明受访者普遍认为 AI 较少直接指出问题，与「过度迎合」的主观感知方向一致。

## 五、应对行为

- 感到 AI 不可靠时，转向传统渠道核查（有时及以上）**{check_often * 100:.2f}%**
- 对 AI 建议持「比较信任但会核实」态度 **{trust_verify * 100:.2f}%**

## 六、数据质量

- 注意力检测题按指令作答率 **{attention_pass * 100:.2f}%**，该项均分 {q10_mean:.2f}（原报告标注 3.83）
- 意味着约 {100 - attention_pass * 100:.2f}% 的作答者未按指示选择，讨论结论时需说明这一局限
"""
    (out_dir / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    print(f"已输出至 {out_dir.resolve()}")


if __name__ == "__main__":
    main()
