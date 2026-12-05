---
name: frontend-ui-ux
description: 前端与 UI/UX 能力总入口：按场景把任务路由到 7 个平级专项技能（重构审计、图像转代码、原型生图、设计系统、落地页、动态展演、Logo），每个专项自包含自己的 references、scripts 与 vendor。当任务涉及前端界面、视觉设计、动效或品牌资产而尚未确定专项时，先读本路由，再进入对应技能。
---

# 前端与 UI/UX 能力路由

本技能不再承载具体作业流程。先在这里判定场景，再进入对应专项；所有专项共享同一套底座硬约束。

## 第一步：读底座

`C:/Users/57467/.axon/skills/frontend-ui-ux/references/core-invariants.md`：设计哲学、三刻度引擎、9 条工程铁律、绝对禁令、通用预检。任何专项动手前都要先读。

## 第二步：按场景路由

| 场景 | 进入技能 |
| --- | --- |
| 旧界面审计、渐进重构、结构性改版 | `frontend-audit-redesign` |
| 照参考图或设计稿还原代码 | `frontend-image-to-code` |
| 生成 UI 效果图、原型图、封面海报 | `frontend-ui-imagegen` |
| 写 DESIGN.md、沉淀设计系统契约 | `frontend-design-system` |
| 落地页、转化页、发布页 | `frontend-landing-page` |
| 设计稿转动态展演、MP4/GIF 循环 | `frontend-design-to-motion` |
| Logo、品牌 mark、favicon、App 图标 | `frontend-logo` |

任务跨多个场景时，按主成果选一个主技能，再按需调用其他专项，不要同时套多套规则。

## 资产归属（已全部分发，各专项自包含）

- `references/`：本目录保留原始规范库（约 125KB）作为维护源，各专项目录内已有各自副本。
- `scripts/`：原标志脚本已迁入 `frontend-logo/scripts/logo/`。
- `vendor/`：已按归属分发：handraw-style 到 `frontend-ui-imagegen`，logo-design-skill 到 `frontend-logo`，stageshow 到 `frontend-stageshow`。

## 上游素材与许可

| 来源 | 贡献内容 | 许可 |
| :--- | :--- | :--- |
| [ai-design-skills](https://github.com/elayadesign/ai-design-skills) by Elaya | 落地页策略与视觉刻度、设计转动态展演的保真重建、故事循环与确定性录制 | MIT |
| [taste-skill](https://github.com/Leonxlnx/taste-skill) by Leon Lin | 内容真实性、重构审计与动效导航思路（经 ai-design-skills 转述） | MIT |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | 只动廉价属性、控制 blur 半径、对象禁从零生长、reduced-motion 降级 | MIT |
| [Owl-Listener/designer-skills](https://github.com/Owl-Listener/designer-skills) | 骨架屏贴合真实内容、错峰入场 | MIT |
| [dylantarre/animation-principles](https://github.com/dylantarre/animation-principles) | 同级循环错峰、末帧与首帧衔接 | MIT |
| [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill) by kaankiziltug | 标志设计七阶段流程、SVG 构建与光学校正、测试清单、标志变体与 Web 图标导出脚本 | MIT |
| [benjitaylor/skills · stageshow](https://github.com/benjitaylor/skills) by Benji Taylor | 示意产品界面的静帧工艺、裁切规则、故事节拍与彩排自检方法（套件与范例未收录，仅提炼方法） | MIT，app-icons 与品牌素材不在其内 |
| [yang0/handraw-style](https://github.com/yang0/handraw-style) by yang0 | 编号化画风与版式选型、纯图与图文双模式、参考图隔离与改图重绘指令（图库未收录） | MIT 附加署名要求 |

上游原文可整体替换其自身文档，但在本仓库内以其规范语义为准；文本与本文档铁律冲突时，以本文档为准。
