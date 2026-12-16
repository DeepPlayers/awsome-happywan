#!/usr/bin/env python3
"""从 data/cases.json 生成案例页与 README（单一数据源，参考 awesome-seedance 结构）。"""
import json, os, re, pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == 'scripts' else HERE / 'outputs/awesome-happywan'
data = json.loads((ROOT / 'data/cases.json').read_text())
cases = data['cases']

CATS = [
    ('cinematic', '电影级画面质感', 'Cinematic Visual Quality', '电影级画面质感'),
    ('dynamic', '动态表现力', 'Dynamic Motion & Performance', '动态表现力'),
    ('multishot', '多镜头与长片段节奏', 'Multi-shot & Long-form Pacing', '多镜头与长片段节奏'),
    ('instruction', '指令执行与视频编辑准确度', 'Instruction Following & Video Editing', '指令执行与视频编辑准确度'),
    ('video-edit', '指令执行与视频编辑准确度', None, None),  # merged into instruction
    ('product', '商品与品牌文字', 'Product & Brand Typography', '商品与品牌文字'),
]
# ordered unique categories
cat_order = []
for c in cases:
    if c['category_zh'] not in [x[1] for x in cat_order]:
        prefix = c['category'].split('-')[0]
        cat_order.append((prefix, c['category_zh']))

def media_path(case_id, kind, name):
    safe = re.sub(r'[^\w.\-]+', '_', name)
    return f'assets/{case_id}/{kind}/{safe}'

def ensure_asset(case, kind, item):
    """返回 (相对路径, 是否已落盘)。素材文件名与 assets 目录一致。"""
    p = media_path(case['id'], kind, item['name'])
    exists = (ROOT / p).exists()
    item['file'] = p
    return p, exists

missing = []
for c in cases:
    for kind in ('input_images', 'input_videos', 'output_videos'):
        for it in c[kind]:
            p, ok = ensure_asset(c, kind, it)
            if not ok:
                missing.append(p)

# ---- case pages ----
(ROOT / 'cases').mkdir(exist_ok=True)
for c in cases:
    lines = [f"# {c['title_zh']}", '']
    lines.append(f"> 分类：{c['category_zh']} ｜ 场景：{c['scene']} ｜ 模型：HappyWan")
    lines.append('')
    if c.get('output_notes'):
        lines += ['**效果点评**：' + c['output_notes'], '']
    lines += ['## Prompt', '']
    if c['prompt']:
        lines += ['```text', c['prompt'], '```', '']
    else:
        lines += ['_原文档未提供该案例的文字 Prompt（以参考素材驱动生成）。_', '']
    if c['input_images']:
        lines += ['## 输入素材（参考图）', '',
                  '> Prompt 中的 `@文件名` 对应下列参考图（仓库内为高清版，文件名可能带 `_高清` 后缀）；`图N` 按列表顺序编号。', '']
        for i, it in enumerate(c['input_images'], 1):
            lines.append(f"- 图{i}：`{it['name']}` — ![]({'../' + it['file']})")
        lines.append('')
    if c['input_videos']:
        lines += ['## 输入素材（参考视频）', '']
        for i, it in enumerate(c['input_videos'], 1):
            lines.append(f"- 视频{i}：[{it['name']}]({'../' + it['file']})")
        lines.append('')
    if c['output_videos']:
        lines += ['## 输出视频', '']
        for it in c['output_videos']:
            lines.append(f"<video src=\"{'../' + it['file']}\" controls width=\"720\"></video>")
            lines.append('')
            lines.append(f"[{it['name']}]({'../' + it['file']})")
        lines.append('')
    lines += ['---', '', f"来源：{c['source']}。素材与视频版权归原权利人所有，本仓库仅作学习研究整理。", '']
    (ROOT / 'cases' / f"{c['id']}.md").write_text('\n'.join(lines))

# ---- README ----
r = []
r += ['# Awesome HappyWan 🎬', '']
r += ['> HappyWan（`happywan` / `happywan-prime`）视频生成模型的精选案例库：完整 Prompt、输入素材、输出视频，附可安装的千问办公视频生成 Skill。', '']
r += [f"![cases](https://img.shields.io/badge/cases-{len(cases)}-blue) ![skill](https://img.shields.io/badge/skill-v1.3.0-green) ![license](https://img.shields.io/badge/code-MIT-lightgrey)", '']
r += ['## 目录', '']
r += ['- [模型水位](#模型水位)']
for prefix, zh in cat_order:
    r.append(f'- [{zh}](#{zh})')
r += ['- [HappyWan 视频生成 Skill](#happywan-视频生成-skill)']
r += ['- [资源与参考](#资源与参考)', '- [贡献指南](#贡献指南)', '']
r += ['## 模型水位', '']
r += ['在 [Higgsfield Arena](https://higgsfield.ai/zh/arena) 15 万+ 轮匿名对战中，HappyWan 胜率 **67.4%**，ELO **1192** 分，位列第一（数据取自源文档时点）。', '']
r += ['## 案例', '']
r += ['每个案例页包含：完整 Prompt、输入参考素材（图/视频/音频）、输出视频与效果点评。', '']
for prefix, zh in cat_order:
    r += [f'### {zh}', '']
    notes = next((c['section_notes'] for c in cases if c['category_zh'] == zh and c['section_notes']), [])
    for n in notes:
        r += [n, '']
    r += ['| 案例 | 场景 | 输入 | 输出 |', '| --- | --- | --- | --- |']
    for c in cases:
        if c['category_zh'] != zh:
            continue
        inputs = []
        if c['prompt']:
            inputs.append('Prompt')
        if c['input_images']:
            inputs.append(f"{len(c['input_images'])} 张参考图")
        if c['input_videos']:
            inputs.append(f"{len(c['input_videos'])} 段参考视频")
        out = c['output_videos'][0]['name'] if c['output_videos'] else '—'
        r.append(f"| [{c['title_zh']}](cases/{c['id']}.md) | {c['scene']} | {' + '.join(inputs) or '—'} | {out} |")
    r.append('')
r += ['## HappyWan 视频生成 Skill', '']
r += ['仓库内置可直接安装的千问办公 Skill：[`skills/happywan-video/`](skills/happywan-video/SKILL.md)（v1.3.0）。', '']
r += ['- **两种计费模式**：按量付费（happywan / happywan-prime）与 Token Plan 套餐（happywan），首次调用时选择，之后可随时切换',
      '- **7 种生成模式**：文生视频、首帧、尾帧、首尾帧、多模态参考、视频编辑、视频延长',
      '- **8 个生成参数**：分辨率（480P/720P/1080P）、时长（2–45s 或智能）、画幅、音轨、尾帧导出、MP4/MOV、水印、任务类型（Token Plan 通道支持其中文档化的 5 个）',
      '- **提示词优化**：提交前询问是否将创意初稿补全为含动作/镜头/素材用法/声音细节的提示词',
      '- **白模预演**：按需在本地生成白模预演视频与可编辑场景',
      '- **提交前置检查**：缺失核心参数集中询问；参考素材数量/大小/时长逐项核验', '']
r += ['### 安装', '']
r += ['1. 将 `skills/happywan-video/` 目录放入千问办公技能目录，或打包为 `.skill` 后在千问办公中导入安装；重启后输入 `/happywan-video` 调用。',
      '2. 首次使用时选择计费模式并自备密钥（不要在聊天中粘贴密钥）：',
      '   - **按量付费**：与百炼业务空间、地域匹配的 DashScope API Key，经环境变量 `DASHSCOPE_API_KEY` 或 macOS 钥匙串配置；',
      '   - **Token Plan**：已订阅套餐并获取 `sk-sp-` 开头的 API Key，经环境变量 `TOKEN_PLAN_API_KEY`（或 `ANTHROPIC_AUTH_TOKEN`）或 macOS 钥匙串配置。',
      '3. 运行环境：Python 3.9+（仅标准库）。按量付费按百炼计费，Token Plan 消耗套餐额度。', '']
r += ['## 资源与参考', '']
r += ['- [HappyWan API 参考（阿里云百炼）](https://docs.bailian.console.aliyun.com/zh/model-studio/happywan-video-generation-api-reference.md)',
      '- [Token Plan 接入视频生成模型](https://docs.bailian.console.aliyun.com/zh/model-studio/token-plan-video-generation.md)',
      '- [临时文件上传](https://docs.bailian.console.aliyun.com/zh/model-studio/get-temporary-file-url.md)',
      '- [异步任务管理](https://docs.bailian.console.aliyun.com/zh/model-studio/manage-asynchronous-tasks.md)',
      '- [Higgsfield Arena 评测](https://higgsfield.ai/zh/arena)', '']
r += ['## 贡献指南', '']
r += ['1. 案例数据唯一来源是 [`data/cases.json`](data/cases.json)；新增案例请同时提交素材与输出视频到 `assets/<case-id>/`。',
      '2. 案例页与 README 由 `scripts/generate.py` 从数据生成，勿手改生成产物。',
      '3. 提交的素材须为本人创作或已获授权；参考素材限制见 Skill 文档（图 ≤50 张/30MB，视频 ≤10 段/2–45s/200MB，音频 ≤10 段/2–45s/15MB）。', '']
r += ['## 许可', '']
r += ['- 代码与 Skill：MIT（见 [LICENSE](LICENSE)）',
      '- 案例整理：CC BY 4.0；Prompt、素材与视频版权归原权利人所有，如有侵权请联系删除。', '']
(ROOT / 'README.md').write_text('\n'.join(r))

# persist enriched cases (with file paths)
(ROOT / 'data/cases.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
print('generated:', len(cases), 'case pages; missing assets:', len(missing))
for p in missing:
    print('MISSING', p)