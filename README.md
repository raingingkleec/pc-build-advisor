# 装机顾问 · PC Build Advisor

一个给 AI 助手用的装机顾问技能：把"说不清自己要什么"的新手，变成一份**可执行、可追溯、带理由**的台式机配置单。

面向中国大陆市场，默认全新配件（低预算时附二手替代方案作对比）。技能会先用大白话采集需求，联网核对型号价格与已知问题，参考内置的性能榜 / 性价比榜做候选排序，并对每个推荐写清「优势 + 适用场景 + 为什么不选同价位其他型号」。

## 能做什么

- **完整装机**：按预算、用途、分辨率推荐 CPU / 显卡 / 主板 / 内存 / SSD / 电源 / 散热 / 机箱八大件，含品牌系列对比。
- **单点决策**：例如「9800X3D 值得买吗」「5070 Ti 和 9070 XT 选哪个」。
- **配置单审查**：查兼容性、电源够不够、合计有没有算错、有没有坑；讲完优劣后自动附**同价位三套方案**（性价比最优 / 颜值 / 颜值+性价比综合），每套都含完整九部件、机器校验合计与相对原配置的差异表。
- **外观效果图（默认必做）**：所有配置单默认生成外观效果图，自主配置会先问一句"要不要图"（每张约 5~10 积分）；生图前先联网搜配置单里具体型号（机箱/散热/显卡/风扇）的外观作参照，禁凭泛化印象画"海景房"。规则见 `references/image-generation-protocol.md`。
- **外观升级**：点名海景房/水冷/灯效时给加价阶梯——≥5 万走 L1/L2/L3 顶配三档，中低预算走 S0~S3「每加多少钱变成什么样」，各档配外观对比效果图。
- **榜单查询**：性能榜与性价比榜，价格刷新后自动重排。
- **风险披露**：对进入对比的每个型号联网检索已知问题，区分官方确认与社区反馈。

## 安装

把本仓库克隆为技能目录即可（目录名必须保持 `pc-build-advisor`）：

```bash
# WorkBuddy / CodeBuddy 用户级技能目录
git clone https://github.com/raingingkleec/pc-build-advisor.git \
  ~/.workbuddy/skills/pc-build-advisor
```

Windows PowerShell：

```powershell
git clone https://github.com/raingingkleec/pc-build-advisor.git `
  "$env:USERPROFILE\.workbuddy\skills\pc-build-advisor"
```

项目级技能则克隆到 `<项目目录>/.workbuddy/skills/pc-build-advisor`。重启助手后即可通过自然语言触发，例如「8 千预算装一台 2K 游戏电脑」。

更新技能：

```bash
cd ~/.workbuddy/skills/pc-build-advisor
git pull
```

## 目录结构

```
SKILL.md                          技能主说明与铁律（工作流入口）
assets/rankings-data.json         榜单数据源：性能分 + 价格 + 型号清单
assets/build-report-template.md   配置单输出模板
references/                       各部件选购指南、品牌指南、已知问题、核价协议
  rankings.md                     自动生成的性能榜 / 性价比榜（勿手改）
  high-budget-aesthetics.md       外观升级：≥5万 L1/L2/L3、<5万 S档加价阶梯
  review-three-plans.md           审查模式三套方案：性价比最优/颜值/综合的生成规则
  image-generation-protocol.md    外观效果图：全部配置默认生图、问询、以具体型号外观作参照、积分告知
scripts/
  update_rankings.py             改价后重排榜单
  power_budget.py                峰值功耗与电源瓦数估算
  validate_build.py              配置单逐项加总与预算校验
examples/                         实测配置单示例（6千入门 / 2万 / 10万外观顶配 / 50万服务器）
  README.md                       示例索引与取舍摘要
```

三个脚本只依赖 Python 3 标准库，无需安装第三方包。

## 维护与刷新

价格快照会过时，推荐前必须按 `references/web-research-protocol.md` 联网核价。刷新榜单：

```bash
python scripts/update_rankings.py \
  --prices '{"9800x3d":2879,"9070xt":7400}' \
  --price-date 2026-11-30
```

数据源中的 `price` 必须是纯数字（元，约数），脚本会写回数据源并重排 `references/rankings.md`。新增 / 下线型号、停产与发布规则见 `references/ranking-refresh-protocol.md`。

欢迎提 Issue 反馈过时价格、错误参数或漏收型号；直接改数据并开 PR 也行。改完记得跑一次 `python scripts/update_rankings.py` 让榜单与数据源保持一致。

## 免责声明

价格、性能分与已知问题记录都是**带日期的快照估算**，不是实时行情或精确跑分。下单前请以京东自营 / 官方旗舰店当日页面为准；配置单仅为选购参考，不承担购买决策责任。

## License

[MIT](LICENSE) © 2026 raingingkleec
