---
name: frontend-image-to-code
description: 把参考图、截图或设计稿还原成代码，要求像素级防漂移。触发：照图还原页面、截图转代码、设计稿实现、按原型图写前端。
---

# 图像转代码（Image-to-Code）

> 动手前必读底座：`references/core-invariants.md`（本技能目录内，含设计哲学、三刻度、工程铁律、绝对禁令、通用预检）。本技能产出必须同时满足底座。

## 工作流

1. **优先图源**：若支持生图且任务重在视觉，先生成高保真参考图；若已有图，直接进入分析。
2. **深度提取 (Deep Inspection)**：严格提取可见文字、排版阶梯、色值、卡片间距、内边距与按钮圆角。
3. **防代码漂移 (Anti-Drift)**：严禁在编码时降级为通用平庸模板，严格忠于参考图的构图与呼吸感。
4. **缺失细节裁决**：按“延续设计系统语言 → 保持间距节奏 → 保持组件家族”的顺位补齐未暴露细节。

## 必读参考

- `references/core-invariants.md`
- `references/styles-and-archetypes.md`
- `references/visual-system-tokens.md`

## 交付前专检

- [ ] 参考图的可见文字、字阶、色值、间距、圆角是否逐项提取过
- [ ] 是否出现降级为通用模板的漂移
