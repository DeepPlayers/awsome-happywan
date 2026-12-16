# Awesome HappyWan 🎬

> HappyWan（`happywan` / `happywan-prime`）视频生成模型的精选案例库：完整 Prompt、输入素材、输出视频，附可安装的千问办公视频生成 Skill。

![cases](https://img.shields.io/badge/cases-15-blue) ![skill](https://img.shields.io/badge/skill-v1.3.0-green) ![license](https://img.shields.io/badge/code-MIT-lightgrey)

## 目录

- [Awesome HappyWan 🎬](#awesome-happywan-)
  - [目录](#目录)
  - [模型水位](#模型水位)
  - [案例](#案例)
    - [电影级画面质感](#电影级画面质感)
    - [动态表现力](#动态表现力)
    - [多镜头与长片段节奏](#多镜头与长片段节奏)
    - [指令执行与视频编辑准确度](#指令执行与视频编辑准确度)
    - [商品与品牌文字](#商品与品牌文字)
  - [HappyWan 视频生成 Skill](#happywan-视频生成-skill)
    - [安装](#安装)
  - [资源与参考](#资源与参考)
  - [贡献指南](#贡献指南)
  - [许可](#许可)

## 模型水位

在 [Higgsfield Arena](https://higgsfield.ai/zh/arena) 15 万+ 轮匿名对战中，HappyWan 胜率 **67.4%**，ELO **1192** 分，位列第一（数据取自源文档时点）。

## 案例

每个案例页包含：完整 Prompt、输入参考素材（图/视频/音频）、输出视频与效果点评。

### 电影级画面质感

皮肤、材质与画面细节表现细腻，光影氛围和粒子光效增强视觉吸引力。

场景：真人短片、动漫作品、品牌广告、UGC 内容。

| 案例 | 场景 | 输入 | 输出 |
| --- | --- | --- | --- |
| [同一个女孩的一百年电影史](cases/girl-100-years-of-cinema.md) | 真人短片 | Prompt + 7 张参考图 | 同一个女孩的一百年电影史.mp4 |

### 动态表现力

打斗、冷兵器等特殊&高动态场景下动作连贯流畅，走位与镜头衔接流畅，真实感强。情绪演绎和微表情感染力强。

MV场景指定音乐对口型准确、表演富有感染力。

场景：运动片段、打斗片段、动作短剧、角色表演、MV制作

| 案例 | 场景 | 输入 | 输出 |
| --- | --- | --- | --- |
| [Y2K 双人女团 MV](cases/y2k-duo-girlgroup-mv.md) | 跳舞场景 | Prompt + 2 张参考图 | Y2K双人女团MV-30s.mp4 |
| [阳光舞房 MV 清新版](cases/sunlit-dance-loft-mv.md) | 跳舞场景 | Prompt + 1 张参考图 | 阳光舞房MV-30s-清新版.mp4 |
| [仓库 Hip-hop 独舞](cases/hiphop-warehouse-dancer.md) | 跳舞场景 | Prompt | hiphop-warehouse-dancer.mp4 |
| [国风瑞兽娃娃废墟飞行（同 Prompt 换风格）](cases/monster-baby-guofeng-flight.md) | 多镜头快速运动场景·国风换风格 | Prompt + 4 张参考图 | 国风瑞兽娃娃废墟飞行-30s.mp4 |

### 多镜头与长片段节奏

结合台词、动作和视线组织景别与切镜，部分原生 45 秒片段兼顾多镜头与叙事节奏。

场景：多镜头短剧、连续剧情片段。

| 案例 | 场景 | 输入 | 输出 |
| --- | --- | --- | --- |
| [港风潮酷城市混剪](cases/hk-style-city-montage.md) | 品牌活动短片 | Prompt | 港风潮酷城市混剪.mp4 |
| [一镜到底画风异化](cases/one-take-style-morph.md) | 连续剧情片段 | Prompt + 1 张参考图 | 一镜到底画风异化.mp4 |

### 指令执行与视频编辑准确度

指令响应准确，对参考输入可控性强，在高复杂场景下仍有惊艳表现，包括音频的指令响应；

视频编辑任务一如既往稳定准确

场景：复杂电影镜头、多参考镜头、视频编辑任务

| 案例 | 场景 | 输入 | 输出 |
| --- | --- | --- | --- |
| [最后的晚餐 45s 原画背景版](cases/last-supper-45s.md) | 复杂电影镜头 | Prompt + 13 张参考图 | 最后的晚餐-45s-原画背景版.mp4 |
| [萌宠万圣节街边游行](cases/pets-halloween-parade.md) | 多参考镜头 | Prompt + 4 张参考图 | 萌宠万圣节街边游行.mp4 |
| [圣诞舞蹈换人](cases/christmas-dance-character-swap.md) | 视频编辑 | Prompt + 1 张参考图 + 1 段参考视频 | 圣诞舞蹈换人-1080P.mp4 |

### 商品与品牌文字

已测案例中，包装小字、品牌文字和店铺招牌呈现准确，UI 动效与 MG 动画节奏流畅。

场景：商品展示、包装特写、UI动效。

| 案例 | 场景 | 输入 | 输出 |
| --- | --- | --- | --- |
| [MAKE IT FLOW 创意软件宣传片](cases/make-it-flow.md) | UI动效 | Prompt | MAKE-IT-FLOW-创意软件宣传片.mp4 |
| [STRIDE URBAN RUNNER 广告片](cases/stride-urban-runner.md) | 商品展示+UI动效 | Prompt + 1 张参考图 | STRIDE-URBAN-RUNNER-广告片.mp4 |
| [无品牌开箱穿搭广告（15s）](cases/unbox-outfit-no-brand.md) | 开箱+单品特写+穿搭转场 | Prompt + 5 张参考图 | 开箱穿搭广告-无品牌-15s.mp4 |

## HappyWan 视频生成 Skill

仓库内置可直接安装的千问办公 Skill：[`skills/happywan-video/`](skills/happywan-video/SKILL.md)（v1.3.0）。

- **两种计费模式**：按量付费（happywan / happywan-prime）与 Token Plan 套餐（happywan），首次调用时选择，之后可随时切换
- **7 种生成模式**：文生视频、首帧、尾帧、首尾帧、多模态参考、视频编辑、视频延长
- **8 个生成参数**：分辨率（480P/720P/1080P）、时长（2–45s 或智能）、画幅、音轨、尾帧导出、MP4/MOV、水印、任务类型（Token Plan 通道支持其中文档化的 5 个）
- **提示词优化**：提交前询问是否将创意初稿补全为含动作/镜头/素材用法/声音细节的提示词
- **白模预演**：按需在本地生成白模预演视频与可编辑场景
- **提交前置检查**：缺失核心参数集中询问；参考素材数量/大小/时长逐项核验

### 安装

1. 将 `skills/happywan-video/` 目录放入千问办公技能目录，或打包为 `.skill` 后在千问办公中导入安装；重启后输入 `/happywan-video` 调用。
2. 首次使用时选择计费模式并自备密钥（不要在聊天中粘贴密钥）：
   - **按量付费**：与百炼业务空间、地域匹配的 DashScope API Key，经环境变量 `DASHSCOPE_API_KEY` 或 macOS 钥匙串配置；
   - **Token Plan**：已订阅套餐并获取 `sk-sp-` 开头的 API Key，经环境变量 `TOKEN_PLAN_API_KEY`（或 `ANTHROPIC_AUTH_TOKEN`）或 macOS 钥匙串配置。
3. 运行环境：Python 3.9+（仅标准库）。按量付费按百炼计费，Token Plan 消耗套餐额度。

## 资源与参考

- [HappyWan API 参考（阿里云百炼）](https://docs.bailian.console.aliyun.com/zh/model-studio/happywan-video-generation-api-reference.md)
- [Token Plan 接入视频生成模型](https://docs.bailian.console.aliyun.com/zh/model-studio/token-plan-video-generation.md)
- [临时文件上传](https://docs.bailian.console.aliyun.com/zh/model-studio/get-temporary-file-url.md)
- [异步任务管理](https://docs.bailian.console.aliyun.com/zh/model-studio/manage-asynchronous-tasks.md)
- [Higgsfield Arena 评测](https://higgsfield.ai/zh/arena)

## 贡献指南

1. 案例数据唯一来源是 [`data/cases.json`](data/cases.json)；新增案例请同时提交素材与输出视频到 `assets/<case-id>/`。
2. 案例页与 README 由 `scripts/generate.py` 从数据生成，勿手改生成产物。
3. 提交的素材须为本人创作或已获授权；参考素材限制见 Skill 文档（图 ≤50 张/30MB，视频 ≤10 段/2–45s/200MB，音频 ≤10 段/2–45s/15MB）。

## 许可

- 代码与 Skill：MIT（见 [LICENSE](LICENSE)）
- 案例整理：CC BY 4.0；Prompt、素材与视频版权归原权利人所有，如有侵权请联系删除。
