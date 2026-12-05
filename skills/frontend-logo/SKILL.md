---
name: frontend-logo
description: 标志设计全流程：Brief、陈词滥调规避、一句话概念、黑白 SVG 工艺、脚本体检、变体导出与使用规范。触发：设计 logo、标志、品牌 mark、favicon、App 图标。
---

# 标志设计（Logo & Mark）

> 动手前必读底座：`references/core-invariants.md`（本技能目录内，含设计哲学、三刻度、工程铁律、绝对禁令、通用预检）。本技能产出必须同时满足底座。

## 工作流

1. **先做 Brief**：名称拼写、业务、受众、3 到 5 个品牌形容词、竞品、硬约束。信息太少就走快速通道，一条消息最多问 5 个问题，或直接声明假设。
2. **列陈词滥调再避开**：显式写出品类的滥俗符号并默认禁用，至少探索两种不同的标志类型。
3. **一句话概念**：先写 8 到 12 个一句话概念，快速打分后只构建最强且最不同的三个。一句能套到竞品身上的话不算概念。
4. **先黑后彩的 SVG**：纯黑白底构建，锚点少，角度只用 0/15/30/45/60/90°，负空间用 `fill-rule="evenodd"`，成品禁用 `<text>`。
5. **调研与渲染都要真跑**：`vendor/logo-design-skill/skills/logo-design/scripts/search_library.py --industry <行业> --summary` 摸品类惯例，`svg_audit.py` 体检，`preview_sheet.py --refs-industry` 出测试页做货架对比，`render_png.py` 出 PNG 亲眼检查，至少循环两轮。
6. **概念检查点停下**：先给灰度概念总览加一句推荐，问要不要做完整套件，用户点头才继续，套件是大部分工作量。
7. **套件与变体**：定稿几何 → 1 到 2 色且单色版仍成立 → 字体与组合锁定 → `presentation_board.py` 出行业样机展示板 → `export_variants.py` 导出黑白单色、横竖组合、favicon 与 App 图标 → 一页使用规范。测试清单逐项过，细节见 `references/logo-design-system.md`。

## 脚本位置

`C:/Users/57467/.axon/skills/frontend-logo/scripts/logo/`（svg_audit.py、render_png.py、preview_sheet.py、export_variants.py、svglib.py）与 `C:/Users/57467/.axon/skills/frontend-logo/vendor/logo-design-skill/`（presentation_board.py 等上游套件）。

## 必读参考

- `references/core-invariants.md`
- `references/logo-design-system.md`

## 交付前专检

- [ ] 16px 是否可认，单色与反白是否成立，角度是否只用 0/15/30/45/60/90
- [ ] 有无活文字或位图，svg_audit 是否 90 分以上且无 FAIL
- [ ] 是否在概念检查点停下来征询后再做整套
