---
name: frontend-landing-page
description: 高转化落地页：需求四问采集、页结构、转化文案、视觉刻度、SEO/AEO、状态矩阵与上线清单。触发：做落地页、landing page、转化页、产品发布页。
---

# 高转化落地页（Landing Page）

> 动手前必读底座：`references/core-invariants.md`（本技能目录内，含设计哲学、三刻度、工程铁律、绝对禁令、通用预检）。本技能产出必须同时满足底座。

## 工作流

1. **意图收紧**：一页只赢一个意图，单一主张、单一受众、单一主行动。落地页不是首页，别把全部导航与全量功能塞进首屏。
2. **先采集后动手**：按 `references/landing-page-system.md` 第 1 节的四组问题一次批量问齐（目的 / 受众 / 证明 / 约束）；缺答就给合理假设并用一行声明，不得卡住构建。
3. **结构先行**：首屏（标题 / 副标 / 单一 CTA / 一条证明 / 主视觉）→ 中段论证（问题到方案 / 利益点 / 三步 / 案例）→ 底部异议处理（FAQ / 风险反转 / 终版 CTA），并在中段插入强制标语揭示区。
4. **文案即转化**：标题走公式、CTA 用动词加所得、利益点写“利益 + 证据”，具体到数字；严禁颠覆、赋能、一站式、极致、无缝这类空话。
5. **视觉落刻度**：字号、间距、圆角、暗色底必须命中 `references/visual-system-tokens.md` 的刻度表，零任意值。
6. **逐段构建**：Hero → 利益点 → 怎么用 → 证明 → FAQ → 终版 CTA，一段一验证，禁止每次迭代重写整页。
7. **上线前补齐**：状态全覆盖（hover / active / focus / loading / empty / error）、SEO 与 AEO、法务与元数据清单逐项过关。

## 必读参考

- `references/core-invariants.md`
- `references/landing-page-system.md`
- `references/visual-system-tokens.md`

## 交付前专检

- [ ] 是否单一主张、单一受众、单一主 CTA
- [ ] 标语揭示区是否在位，SEO 与 AEO、法务与元数据是否齐备
