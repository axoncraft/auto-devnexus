---
name: frontend-audit-redesign
description: 既有前端项目的 360 度设计坏味道审计与渐进式重构，保护路由、URL、SEO 与埋点。触发：界面老气要升级、设计审计、保留式演进、结构性改版、重构旧页面。
---

# 既有前端重构审计（Audit & Redesign）

> 动手前必读底座：`references/core-invariants.md`（本技能目录内，含设计哲学、三刻度、工程铁律、绝对禁令、通用预检）。本技能产出必须同时满足底座。

## 工作流

1. **扫描诊断**：阅读现有代码，对照 `references/audit-and-redesign-guide.md` 识别坏味道。
2. **策略定性**：明确为“保留式演进 (Preserve)”还是“结构性颠覆 (Overhaul)”。
3. **渐进升级**：遵循 **字体替换 → 调色盘收敛 → 交互反馈 → 布局间距 → 消除套路组件 → 补齐加载/空状态** 的低风险高回报链条。
4. **安全防线**：坚决不破坏既有路由、URL、SEO 元数据与核心分析埋点。

## 必读参考

- `references/core-invariants.md`
- `references/audit-and-redesign-guide.md`
- `references/styles-and-archetypes.md`
- `references/visual-system-tokens.md`

## 交付前专检

- [ ] 是否已明确 Preserve 还是 Overhaul，并写进交付说明
- [ ] 既有路由、URL、SEO 元数据、分析埋点是否全部保留
