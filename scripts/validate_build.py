#!/usr/bin/env python3
"""配置单价格核算器：逐项加总、核对声称合计、检查是否超预算。

用途：杜绝"单项报价都对、合计却凭感觉写"的错误。
技能铁律：任何配置单在输出前必须先跑本脚本，合计以脚本输出为准。

用法：
  python validate_build.py --file build.json
  python validate_build.py --items '[{"name":"CPU","low":590,"high":810}, ...]' \
      --claimed-low 5900 --claimed-high 6200 --budget 6000

build.json 格式：
{
  "budget": 13000,
  "claimed_low": 12800,
  "claimed_high": 13400,
  "items": [
    {"name": "CPU", "model": "Ryzen 9 9950X", "low": 2640, "high": 2680},
    {"name": "显卡", "model": "RTX 5070 Ti 16G", "low": 10200, "high": 10200}
  ]
}

退出码：0=合计一致且不超预算；1=合计不一致或超预算（禁止输出该配置单）。
"""

import argparse
import json
import sys


def validate(cfg):
    items = cfg.get("items", [])
    if not items:
        raise ValueError("items 为空，无法核算")

    lines = []
    lines.append(f"{'部件':<8} {'型号':<26} {'下限':>8} {'上限':>8}")
    lines.append("-" * 54)
    low_total = 0.0
    high_total = 0.0
    for it in items:
        name = str(it.get("name", "?"))
        model = str(it.get("model", ""))[:24]
        low = float(it["low"])
        high = float(it["high"])
        if high < low:
            raise ValueError(f"{name} 的价格上限 {high} 小于下限 {low}")
        low_total += low
        high_total += high
        lines.append(f"{name:<8} {model:<26} {low:>8.0f} {high:>8.0f}")

    lines.append("-" * 54)
    lines.append(f"{'合计':<8} {'':<26} {low_total:>8.0f} {high_total:>8.0f}")

    ok = True
    budget = cfg.get("budget")
    if budget is not None:
        budget = float(budget)
        diff_low = low_total - budget
        diff_high = high_total - budget
        if diff_high > 0:
            ok = False
            lines.append(
                f"[超预算] 预算 {budget:.0f} 元，合计上限 {high_total:.0f} 元，"
                f"超出 {diff_high:.0f} 元（下限已超 {max(0, diff_low):.0f} 元）。"
            )
        else:
            lines.append(
                f"[预算通过] 预算 {budget:.0f} 元，合计 {low_total:.0f}~{high_total:.0f} 元，"
                f"余量 {budget - high_total:.0f}~{budget - low_total:.0f} 元。"
            )

    claimed_low = cfg.get("claimed_low")
    claimed_high = cfg.get("claimed_high")
    if claimed_low is not None or claimed_high is not None:
        cl = float(claimed_low if claimed_low is not None else low_total)
        ch = float(claimed_high if claimed_high is not None else high_total)
        lines.append(f"文档声称合计：{cl:.0f}~{ch:.0f} 元")
        if abs(cl - low_total) > max(50, low_total * 0.01) or abs(ch - high_total) > max(50, high_total * 0.01):
            ok = False
            lines.append(
                f"[合计错误] 文档合计与逐项加总不符（下限差 {low_total - cl:+.0f} 元，"
                f"上限差 {high_total - ch:+.0f} 元）。必须按脚本合计改写文档。"
            )
        else:
            lines.append("[合计一致] 文档合计与逐项加总相符。")

    # 单项占比提示：任一项超过合计 55% 时提醒（通常是显卡）
    for it in items:
        low = float(it["low"])
        if low_total and low / low_total > 0.55:
            lines.append(
                f"[占比提示] {it.get('name')}（{it.get('model', '')}）"
                f"占合计下限 {low / low_total * 100:.0f}%，"
                f"核对预算时优先确认这一项是否可降级。"
            )

    lines.append("[结果] " + ("通过，可以输出配置单。" if ok else "未通过，禁止输出，先改配置或改合计。"))
    return ok, "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="配置单价格核算器")
    ap.add_argument("--file", help="配置 JSON 文件路径")
    ap.add_argument("--items", help="items 的 JSON 数组字符串")
    ap.add_argument("--budget", type=float, help="预算上限（元）")
    ap.add_argument("--claimed-low", type=float, help="文档中写的合计下限")
    ap.add_argument("--claimed-high", type=float, help="文档中写的合计上限")
    args = ap.parse_args()

    try:
        if args.file:
            with open(args.file, encoding="utf-8") as f:
                cfg = json.load(f)
        elif args.items:
            cfg = {"items": json.loads(args.items)}
        else:
            ap.error("必须提供 --file 或 --items")
        if args.budget is not None:
            cfg["budget"] = args.budget
        if args.claimed_low is not None:
            cfg["claimed_low"] = args.claimed_low
        if args.claimed_high is not None:
            cfg["claimed_high"] = args.claimed_high
        ok, report = validate(cfg)
    except (ValueError, KeyError, json.JSONDecodeError, OSError) as exc:
        print(f"[输入错误] {exc}", file=sys.stderr)
        sys.exit(1)

    print(report)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
