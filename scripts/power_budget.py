#!/usr/bin/env python3
"""装机电源功率估算工具。

用法示例：
  python power_budget.py --cpu 9800X3D --gpu 5070Ti
  python power_budget.py --cpu 125 --gpu 300 --others 150
  python power_budget.py --list

内置数值是近似峰值功耗，不是官方精确值；实际选型前必须联网核对型号规格。
输出为建议的电源额定瓦数、12V 输出能力估计与接口注意事项。
"""

import argparse
import math
import sys

# 近似峰值功耗（W）。TDP 不等于峰值，尤其 Intel K 系列和高端显卡的瞬时尖峰更高。
CPU_PEAK = {
    "9800x3d": 160, "9850x3d": 170, "9950x3d": 200, "9900x3d": 180,
    "9950x3d2": 230, "7800x3d": 145, "5700x3d": 145,
    "9700x": 110, "9600x": 100, "9950x": 230, "9900x": 170,
    "9700": 100, "9600": 90, "5700x3d": 145, "5800x3d": 145,
    "5600x": 95, "5600": 95, "7500f": 100, "7600": 105,
    "265k": 250, "265kf": 250, "245k": 190, "245kf": 190,
    "285k": 280, "275hx": 200,
    "14900k": 280, "14900kf": 280, "14700k": 250, "14700kf": 250,
    "14600k": 190, "14600kf": 190, "13600kf": 190, "13400f": 150,
    "12400f": 120, "12100f": 90,
}

# (近似峰值功耗 W, 供电接口描述)
GPU_PEAK = {
    "5090": (575, "12V-2x6（必须原生线，禁止转接）"),
    "5080": (360, "12V-2x6 / 12VHPWR"),
    "5070ti": (300, "12V-2x6 / 12VHPWR"),
    "5070": (250, "12V-2x6 / 12VHPWR"),
    "5060ti": (180, "8pin"),
    "5060": (145, "8pin"),
    "4090": (450, "12VHPWR（必须原生线，插到底）"),
    "4080s": (320, "12VHPWR"), "4080": (320, "12VHPWR"),
    "4070tis": (285, "12VHPWR / 8pin"), "4070ti": (285, "12VHPWR"),
    "4070s": (220, "8pin"), "4070": (200, "8pin"),
    "4060ti": (165, "8pin"), "4060": (115, "8pin"),
    "9070xt": (304, "8pin x2"), "9070": (220, "8pin x2"),
    "9060xt": (160, "8pin"),
    "7900xtx": (355, "8pin x2"), "7900xt": (315, "8pin x2"),
    "7800xt": (263, "8pin x2"), "7700xt": (245, "8pin x1~2"),
    "b580": (190, "8pin"),
    "a770": (225, "8pin x2"), "a750": (225, "8pin x2"),
}

# 榜单 id（assets/rankings-data.json）到功耗表键的别名，保证两个脚本可互相引用
GPU_ALIASES = {
    "9060xt16": "9060xt", "9060xt8": "9060xt",
    "5060ti16": "5060ti", "5060ti8": "5060ti",
    "5090dv2": "5090", "9070gre": "9070",
    "9050": ("150", "8pin"),
}


def normalize(name: str) -> str:
    return name.lower().replace(" ", "").replace("-", "").replace("_", "")


def lookup_cpu(value: str):
    key = normalize(value)
    if key in CPU_PEAK:
        return CPU_PEAK[key], value
    try:
        return float(value), None
    except ValueError:
        return None, None


def lookup_gpu(value: str):
    key = normalize(value)
    for alias in (key, key.replace("rtx", ""), key.replace("rx", "")):
        if alias in GPU_PEAK:
            return GPU_PEAK[alias], value
        if alias in GPU_ALIASES:
            target = GPU_ALIASES[alias]
            if isinstance(target, tuple):
                return (float(target[0]), target[1]), None
            return GPU_PEAK[target], value
    try:
        return (float(value), "未提供接口信息，需核对显卡规格"), None
    except ValueError:
        return None, None


def main():
    parser = argparse.ArgumentParser(description="估算装机电源功率与接口需求")
    parser.add_argument("--cpu", help="CPU 型号或峰值功耗数字（W）")
    parser.add_argument("--gpu", help="显卡型号或峰值功耗数字（W）")
    parser.add_argument("--others", type=float, default=120,
                        help="其他部件功耗（W），默认 120；多硬盘/多风扇可取 150")
    parser.add_argument("--headroom", type=float, default=1.25,
                        help="余量系数，默认 1.25；旗舰显卡或长期高负载取 1.3")
    parser.add_argument("--list", action="store_true", help="列出内置型号")
    args = parser.parse_args()

    if args.list:
        print("内置 CPU 峰值功耗（W，近似）:")
        for k, v in sorted(CPU_PEAK.items()):
            print(f"  {k:<12} {v}")
        print("\n内置 GPU 峰值功耗（W，近似）与供电接口:")
        for k, (v, c) in sorted(GPU_PEAK.items()):
            print(f"  {k:<12} {v:>4}  {c}")
        return 0

    if not args.cpu or not args.gpu:
        parser.error("必须提供 --cpu 与 --gpu（型号或功耗数字）")

    cpu, cpu_model = lookup_cpu(args.cpu)
    gpu_info, gpu_model = lookup_gpu(args.gpu)
    if cpu is None or gpu_info is None:
        unknown = args.cpu if cpu is None else args.gpu
        print(f"无法识别：{unknown}\n用 --list 查看内置型号，或直接输入功耗数字，例如 --cpu 125 --gpu 300")
        return 2

    gpu_w, connector = gpu_info
    peak_total = cpu + gpu_w + args.others
    recommended = math.ceil(peak_total * args.headroom / 50) * 50
    twelve_v_current = peak_total / 12

    print("=== 电源功率估算（近似值，选型前请联网核对）===")
    print(f"CPU：{cpu_model or args.cpu}  峰值约 {cpu:.0f} W")
    print(f"显卡：{gpu_model or args.gpu}  峰值约 {gpu_w} W")
    print(f"其他部件：{args.others:.0f} W")
    print(f"整机瞬时峰值合计：约 {peak_total:.0f} W")
    print(f"余量系数：{args.headroom:.2f}")
    print(f"建议电源额定功率：{recommended:.0f} W")
    print(f"12V 输出能力建议：至少约 {twelve_v_current:.0f} A（额定，非峰值）")
    print(f"显卡供电接口：{connector}")
    if "12V-2x6" in connector or "12VHPWR" in connector:
        print("注意：优先选择 ATX 3.1 电源并使用原生 12V-2x6 线材，插到底并避免弯折；禁止用一转多转接线。")
    if recommended >= 850:
        print("注意：高端显卡瞬时尖峰明显，优先选 80Plus 金牌及以上、12V 单路输出的主流型号。")
    print("提示：以上为估算，不等于官方规格；最终以厂商建议电源功率和实测评测为准。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
