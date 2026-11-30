#!/usr/bin/env python3
"""配件性能榜 / 性价比榜生成与刷新工具。

数据源：assets/rankings-data.json（性能分稳定，价格需定期联网刷新）
产出：  references/rankings.md（性能榜 + 性价比榜，按性价比公式自动重排）

用法：
  # 1) 用当前数据重新生成榜单（改价后重排）
  python update_rankings.py

  # 2) 用联网核到的新价格刷新部分型号，再重排（推荐）
  python update_rankings.py --prices '{"9800x3d":2399,"9070xt":6499}' --price-date 2026-11-25

  # 3) 从 JSON 文件读取价格更新
  python update_rankings.py --prices-file new_prices.json --price-date 2026-11-25

  # 4) 只重排某个品类
  python update_rankings.py --category gpu

性价比分 = (性能分 / 价格) 归一化到本品类最高 = 100。
性能分是相对指数快照，价格是约数；脚本只做确定性计算，不做联网。
联网核价请遵循 references/web-research-protocol.md，再把价格喂给本脚本。
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = SKILL_DIR / "assets" / "rankings-data.json"
OUTPUT_PATH = SKILL_DIR / "references" / "rankings.md"


def load_data(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def apply_prices(data, price_map, price_date):
    """按 id -> 新价格 更新数据文件中的价格与价格日期。返回更新数量。"""
    if not price_map:
        return 0
    updated = 0
    known_ids = set()
    for cat in data["categories"].values():
        for item in cat["items"]:
            known_ids.add(item["id"])
    unknown = set(price_map) - known_ids
    if unknown:
        print(f"警告：以下 id 不在数据源中，已忽略：{', '.join(sorted(unknown))}", file=sys.stderr)
    for cat in data["categories"].values():
        for item in cat["items"]:
            if item["id"] in price_map:
                item["price"] = float(price_map[item["id"]])
                item["price_date"] = price_date
                updated += 1
    return updated


def save_data(data, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def is_price_verified(item):
    """价格是否为直接核到的报价。未核实（类比/估算）的型号不参与性价比排名。"""
    return item.get("price_confidence", "verified") == "verified"


def value_scores(items):
    """性价比分：per-price 归一化到最高 100。只用直接核实的报价参与，防止估算价冒充榜首。"""
    ratios = {it["id"]: it["perf"] / it["price"] for it in items if is_price_verified(it)}
    top = max(ratios.values()) if ratios else 1
    return {k: round(v / top * 100, 1) for k, v in ratios.items()}


def render_table(items, key, value_map=None):
    """按 key 排序输出 markdown 表格。"""
    lines = ["| 排名 | 型号 | 档位 | 性能分 | 参考价(元) | 性价比分 | 要点 |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    ranked = sorted(items, key=lambda x: x[key], reverse=True)
    for i, it in enumerate(ranked, 1):
        vs = f"{value_map[it['id']]:.1f}" if value_map and it["id"] in value_map else "-"
        note = it.get("note", "")
        lines.append(
            f"| {i} | {it['name']} | {it['tier']} | {it['perf']} | "
            f"{it['price']:.0f} | {vs} | {note} |"
        )
    return "\n".join(lines)


def render(data, only_category=None, stale_days=30, today=None):
    today = today or date.today()
    out = []
    out.append("# 配件性能榜 / 性价比榜（自动生成）")
    out.append("")
    out.append("> 本文件由 `scripts/update_rankings.py` 生成，**请勿手动编辑**。")
    out.append("> 改价或联网刷新后重新运行脚本即可自动重排。")
    out.append("")
    meta = data["meta"]
    out.append(f"- 数据快照日期：{meta['snapshot_date']}")
    out.append(f"- 生成日期：{today.isoformat()}")
    out.append(f"- 性能分基准：公开评测相对指数（非厂商跑分），见各品类说明")
    out.append(f"- 性价比公式：{meta['value_formula']}")
    out.append(f"- 价格口径：{meta['price_basis']}")
    out.append("")
    out.append("> **警告**：性能分与价格均为快照估算。实际推荐前必须联网核价并说明数据时效；"
               "禁止把此分数当成精确跑分或实时价格输出给用户。")
    out.append("")

    # 新鲜度检查
    stale_items = []
    for cat in data["categories"].values():
        for it in cat["items"]:
            pd = it.get("price_date", "")
            try:
                y, m = (int(x) for x in pd.split("-")[:2])
                age = (today - date(y, m, 1)).days
                if age > stale_days:
                    stale_items.append(f"{it['name']}({pd})")
            except (ValueError, IndexError):
                stale_items.append(f"{it['name']}(日期缺失)")
    if stale_items:
        out.append(f"> **过期提示**：{len(stale_items)} 个型号价格超过 {stale_days} 天未刷新，"
                   f"性价比排名可能失真：{', '.join(stale_items[:12])}"
                   + (" 等" if len(stale_items) > 12 else ""))
        out.append("")

    for cid, cat in data["categories"].items():
        if only_category and cid != only_category:
            continue
        out.append(f"## {cat['name']}")
        out.append("")
        out.append(f"基准：{cat['benchmark']}")
        out.append("")
        out.append(f"说明：{cat['note']}")
        out.append("")
        vmap = value_scores(cat["items"])
        out.append("### 性能排行榜")
        out.append("")
        out.append(render_table(cat["items"], "perf", vmap))
        out.append("")
        out.append("### 性价比排行榜（性能 / 价格）")
        out.append("")
        out.append("| 排名 | 型号 | 档位 | 性价比分 | 性能分 | 参考价(元) | 要点 |")
        out.append("| --- | --- | --- | --- | --- | --- | --- |")
        verified_items = [it for it in cat["items"] if it["id"] in vmap]
        if len(verified_items) < len(cat["items"]):
            skipped = [it["name"] for it in cat["items"] if it["id"] not in vmap]
            out.append(f"> 价格未直接核实、已从性价比榜剔除：{', '.join(skipped)}"
                       "（仅保留在性能榜；核到真实报价后再用 `--prices` 刷新即可参与排名）")
            out.append("")
        for i, it in enumerate(sorted(verified_items, key=lambda x: vmap[x["id"]], reverse=True), 1):
            note = it.get("note", "")
            out.append(f"| {i} | {it['name']} | {it['tier']} | {vmap[it['id']]:.1f} | "
                       f"{it['perf']} | {it['price']:.0f} | {note} |")
        out.append("")

    q = data.get("qualitative", {})
    if q and not only_category:
        out.append("## 不做纯数字排名的品类（电源 / 主板）")
        out.append("")
        out.append(f"> {q.get('note', '')}")
        out.append("")
        for key in ("psu", "motherboard"):
            block = q.get(key)
            if not block:
                continue
            out.append(f"### {block['title']}")
            out.append("")
            out.append(f"**为什么不按性价比排名**：{block['why_no_value_rank']}")
            out.append("")
            out.append("| 档位 | 代表系列 | 适用场景 |")
            out.append("| --- | --- | --- |")
            for t in block["tiers"]:
                out.append(f"| {t['tier']} | {t['series']} | {t['use']} |")
            out.append("")

    out.append("---")
    out.append("")
    out.append("刷新方式：联网核价 → `python scripts/update_rankings.py --prices '{...}' "
               "--price-date YYYY-MM-DD` → 排名自动重排。详见 `ranking-refresh-protocol.md`。")
    out.append("")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="生成/刷新配件性能与性价比排行榜")
    parser.add_argument("--prices", help="JSON 字符串，id -> 新价格，如 '{\"9800x3d\":2399}'")
    parser.add_argument("--prices-file", help="包含 id -> 新价格 的 JSON 文件路径")
    parser.add_argument("--price-date", help="新价格的采集日期，如 2026-11-25")
    parser.add_argument("--category", help="只生成指定品类（如 gpu / cpu_gaming），不写全量文件")
    parser.add_argument("--output", help="输出 md 路径（默认 references/rankings.md）")
    parser.add_argument("--dry-run", action="store_true", help="只打印不写文件")
    args = parser.parse_args()

    data = load_data(DATA_PATH)

    price_map = {}
    if args.prices_file:
        with open(args.prices_file, "r", encoding="utf-8") as f:
            price_map.update(json.load(f))
    if args.prices:
        try:
            price_map.update(json.loads(args.prices))
        except json.JSONDecodeError as e:
            parser.error(f"--prices 不是合法 JSON：{e}")

    if price_map:
        pdate = args.price_date or date.today().isoformat()
        n = apply_prices(data, price_map, pdate)
        print(f"已刷新 {n} 个型号的价格（采集日期 {pdate}）")
        if not args.dry_run:
            save_data(data, DATA_PATH)
        else:
            print("dry-run：价格更新仅在本次渲染生效，未写回数据源")

    content = render(data, only_category=args.category)
    output = Path(args.output) if args.output else OUTPUT_PATH
    if args.dry_run:
        print(content)
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        with open(output, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"榜单已生成：{output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
