# 贡献指南

## 新增案例

1. 在 `data/cases.json` 的 `cases` 数组中新增一条记录，字段参考现有案例：
   - `id`：kebab-case 唯一标识
   - `category` / `category_zh`：分类
   - `title_zh` / `scene`：标题与场景
   - `prompt`：完整提示词原文（保留时间轴分镜结构）
   - `input_images` / `input_videos` / `output_videos`：素材清单（`name`、`file`、`size`）
   - `output_notes`：效果点评（可选）
2. 将素材放入 `assets/<id>/input_images/`、`assets/<id>/input_videos/`，输出视频放入 `assets/<id>/output_videos/`。
3. 运行 `python3 scripts/generate.py` 重新生成案例页与 README。
4. 提交 PR。

## 规则

- `README.md` 与 `cases/*.md` 是生成产物，请勿手改；改 `data/cases.json` 后重新生成。
- 素材须为本人创作或已获授权；注明原始来源。
- 单个视频建议 ≤100MB；更大文件请使用 Git LFS 或外链并在案例页注明。
- 参考素材规格（HappyWan API 限制）：参考图 ≤50 张、单张 ≤30MB；参考视频 ≤10 段、单段 2–45s、总时长 ≤45s、单文件 ≤200MB；参考音频 ≤10 段、单段 2–45s、总时长 ≤45s、单文件 ≤15MB。