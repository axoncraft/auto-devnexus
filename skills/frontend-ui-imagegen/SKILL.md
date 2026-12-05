---
name: frontend-ui-imagegen
description: 生成 Web/App 界面原型图与插画类资产：Web 一段一图、Mobile 真机框架流、手绘编号化提示词。触发：生成 UI 效果图、原型图、文章封面、海报、组图、信息图。
---

# 界面原型生图（UI ImageGen）

> 动手前必读底座：`references/core-invariants.md`（本技能目录内，含设计哲学、三刻度、工程铁律、绝对禁令、通用预检）。本技能产出必须同时满足底座。

## 工作流

1. **Web 分段硬规则**：**1 Section = 1 张独立横屏图 (16:9 / 16:10)**。严禁将多 Section 压缩为一张长图（详见 `references/image-generation-prompts.md`）。
2. **Mobile 原型流规则**：默认置于精致手机真机框架（Phone Mockup）内，保障多 Screen 间色彩、字体与组件的严格一致性。
3. **插画类资产走编号化提示词**：文章封面、海报、组图、信息图、漫画分镜、IP 与电商图，用画风编号加版式编号加主题色的方法构建中英双语提示词；主题逐字保留，垫图必须追加隔离或重绘指令，提示词正文禁止出现任何编号。图鉴与脚本已收录在 `vendor/handraw-style/`：先开 `skills/handdraw-style-prompter/gallery/index.html` 挑画风，再跑 `scripts/prompt_style.py`。见 `references/handdrawn-style-prompting.md`。

## 资产位置

`C:/Users/57467/.axon/skills/frontend-ui-imagegen/vendor/handraw-style/`：图鉴开 `skills/handdraw-style-prompter/gallery/index.html`，提示词脚本 `scripts/prompt_style.py`。

## 必读参考

- `references/core-invariants.md`
- `references/image-generation-prompts.md`
- `references/handdrawn-style-prompting.md`

## 交付前专检

- [ ] Web 是否严格一段一张独立横屏图，未压成长图
- [ ] Mobile 多屏是否在统一真机框架内且色彩字体组件一致
- [ ] 插画提示词正文是否不含任何编号，垫图是否追加隔离或重绘指令
