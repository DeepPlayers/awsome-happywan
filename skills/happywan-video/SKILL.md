---
name: happywan-video
name_en: HappyWan Video Generation
name_zh: HappyWan 视频生成
version: 1.3.0
description: Generates, edits, and extends HappyWan videos in Alibaba Cloud Model Studio with happywan or happywan-prime, via pay-as-you-go or a Token Plan subscription (switchable anytime). Also optimizes HappyWan video prompts and makes editable whitebox/clay previsualizations on request. Use for text-to-video, keyframes, multimodal references, video editing, extension, or task recovery.
description_en: Generates, edits, and extends HappyWan videos in Alibaba Cloud Model Studio with happywan or happywan-prime, via pay-as-you-go or a Token Plan subscription (switchable anytime). Also optimizes HappyWan video prompts and makes editable whitebox/clay previsualizations on request. Use for text-to-video, keyframes, multimodal references, video editing, extension, or task recovery.
description_zh: 通过阿里云百炼调用 happywan 或 happywan-prime，支持按量付费与 Token Plan 套餐两种计费模式（可随时切换），覆盖文生视频、首尾帧、多模态参考、视频编辑与延长、任务恢复，也支持 HappyWan 提示词优化和白模预演。
argument-hint: Describe the shot or attach media; say whether to optimize the prompt, create a whitebox preview, or generate the final video
argument-hint-en: Describe the shot or attach media; say whether to optimize the prompt, create a whitebox preview, or generate the final video
argument-hint-zh: 描述镜头或附上素材，说明是优化提示词、做白模预演，还是生成成片
user-invocable: true
---

# HappyWan Video Generation

Respond in the user's language. For cloud generation and task operations use the bundled [happywan.py](happywan.py) with Python 3.9+ on the user's desktop. The client uses only the Python standard library. Do not substitute HappyHorse, Wan 3.0, a gateway model, or another model ID.

## Choose the workflow before credential checks

- **Prompt only** (e.g. “只优化提示词”): read [prompt optimization](references/happywan-pe.md) and return the revised prompt. Do not require a model, account, or generation settings to draft it; ask only if a missing detail changes the prompt materially. Do not authenticate, upload, or submit.
- **Whitebox previs** (e.g. “做白模预演”): only run it on an explicit request. Read [whitebox previsualization](references/happywan-clay-render.md), build and render locally, and return the preview video and editable scene. A request to reference an existing whitebox clip does not authorize creating a replacement. Do not authenticate, upload, or generate the final video for a preview-only request. If asked for both a new preview and final video, present the checked preview and confirm its use and role before sending it as a `reference_video`, unless the user already explicitly authorized proceeding with the rendered preview and stated its role.
- **Generate, edit, or extend**: confirm the missing settings and the optional prompt step below, then build and validate the request. Load the prompt guide only if the user wants optimization. The original cloud generation constraints still apply even when a guide suggests a creative workflow.
- **Status, download, cancel, or resume**: use the existing task workflow; do not offer optimization or a preview, or create a new task.

## First use: choose the billing mode, then bring your own key

**On the first generation request in a conversation, ask the user to choose the billing mode** (include it in the grouped settings confirmation): **pay-as-you-go** (`billing=pay-as-you-go`, the default; billed per generated video against their Model Studio workspace) or **Token Plan** (`billing=token-plan`; a subscribed token package, billed from the subscription quota). Do not pick silently. If the user has already stated a mode, or supplied only one kind of credential context (e.g. a Token Plan key or a workspace ID), treat that as the choice. **The user may switch modes at any time** on request (e.g. “换成 Token Plan” / “切回按量付费”): apply the new mode to subsequent submissions, re-check the mode-specific constraints below, and re-run the local credential check for the new mode. Existing tasks stay on the channel they were submitted through — always query, resume, or cancel them with their original mode; never move a task between channels.

### Pay-as-you-go mode

1. Obtain the Alibaba Cloud Model Studio **workspace ID**, **region**, and chosen model (`happywan` standard or `happywan-prime` faster tier). Ask only for missing choices; never silently substitute a model. Supported regions: `cn-beijing`, `ap-southeast-1`, `ap-northeast-1`, `eu-central-1`, `us-east-1`, `cn-hongkong`.
2. The user must supply their own DashScope API key for that workspace and region. If the local check below cannot find one, guide the user to provide it through their local credential environment (`DASHSCOPE_API_KEY` in the process running the tool). On macOS, a reusable alternative is Keychain Access → create a generic password under `com.alibaba.happywan.dashscope`, account `WORKSPACE_ID@REGION`, with the key as its password. For one-off CLI use, launch `submit` or `status` in an interactive Terminal; it prompts without echoing if no configured key is available. GUI apps do not automatically inherit environment variables from a separate Terminal window.

### Token Plan mode

1. Requires an active **Token Plan subscription** and its API key starting with `sk-sp-`. This channel serves **`happywan` only** (not `happywan-prime`) through the fixed Beijing endpoint `https://token-plan.cn-beijing.maas.aliyuncs.com`; no workspace ID or region is needed or accepted. If the user asks for `happywan-prime` on Token Plan, explain it is unavailable there and offer pay-as-you-go instead — never substitute silently.
2. Credential lookup order: `TOKEN_PLAN_API_KEY`, then `ANTHROPIC_AUTH_TOKEN` environment variable, then macOS Keychain generic password under `com.alibaba.happywan.tokenplan` (account `default`), then a non-echoing interactive Terminal prompt. Guide the user to configure one of these locally; the same no-key-in-chat rules apply.
3. Mode-specific limits (enforced by `validate`): only the documented parameters `reference_task_type`, `resolution`, `ratio`, `duration`, `audio` are accepted — do not send `return_last_frame`, `output_format`, or `watermark`; if the user needs a tail frame, MOV output, or watermark control, explain these are not documented for Token Plan and offer pay-as-you-go. Media must be public HTTP(S) URLs, Model Studio `oss://` URLs, or images/audio ≤5 MB as Base64/local files (inlined, never auto-uploaded); local videos require a URL first. The `list` command is unavailable on this channel — track `task_id`s from submit receipts and use `status`. Video generation consumes subscription quota; check the console usage page for details.

### Key handling (both modes)

Never ask for the key in ordinary chat. Never copy one into a command line argument, request JSON, repository, skill archive, memory, subagent prompt, or output. Do not inspect unrelated credential storage. An expired or rejected key must be replaced by the user through the same secure channel. Requests run against the user's own account and may incur charges or consume quota.

```bash
python3 /path/to/happywan-video/happywan.py auth-check --workspace-id WORKSPACE_ID --region cn-beijing
python3 /path/to/happywan-video/happywan.py auth-check --billing token-plan
```

`auth-check` is local and never produces a charge. It reports only key availability/source for the selected mode, not whether the key actually authenticates. Offline validation does not need credentials.

## Confirm generation settings before submission

Apply this step to a new generation, edit, or extension request, not to status, download, cancellation, or resuming an existing task. Read the current request and relevant answers before asking. Treat an unambiguous description (e.g. “用这张图作为首帧”, “720p”, “8 秒”, or “智能时长”) as a supplied value; do not ask the user to repeat it.

**Ask about each missing core setting in one grouped interaction and wait for the answers before building or submitting the request:**

1. **Generation mode / media roles.** Offer modes that fit the available input: text-to-video, first frame, last frame, first-and-last frames, multimodal reference, video edit, or video extension. If images were only attached or described as “图生视频”, do not assume they are strict keyframes: ask whether they are first/last frames or loose visual references. With a video and unclear intent, distinguish reference, edit, and extend; for extension, confirm the direction if missing. Translate the chosen user-facing mode to `reference_task_type` and `input.media[].type` using the table below. Several modes share the API value `auto`; that default is not a substitute for confirming the mode and media roles.
2. **Resolution.** Ask the user to choose `480P`, `720P`, or `1080P`. State the provider default (`1080P`) when offering it as a choice. Descriptions like “高清” without an explicit tier are not a selection.
3. **Duration.** Ask for a whole number of seconds from `2` to `45`, or the explicitly chosen smart duration (`-1`, provider default). For video edit the API fixes `duration=-1`; explain that it follows the source approximately and do not offer a duration choice. For extension, clarify whether the duration refers to the new segment (one-way) or the full returned clip (two-way). If a duration exceeds the API limit, ask the user to choose a supported duration or approve splitting; never silently clamp or split.

Use the structured question tool when available; otherwise ask the grouped questions in text and wait. Ask only about fields still missing or incompatible after an answer. An explicit request to use defaults or let you choose permits recommendations for unspecified settings; state the choices before proceeding, and still resolve any essential media role that cannot be inferred. Do not treat a skipped choice, an API default, or a generic “generate” request as permission to pick a missing core setting.

**Optional prompt optimization (ask before the first submission):** When a new paid generation, edit, or extension has a brief or prompt, and the user has not made this choice, offer “Optimize the prompt” or “Use the original” as a separate choice in the same confirmation round as the missing settings. Offer it even if no settings are missing. Do not ask again if the user already requested optimization, explicitly required exact wording, declined, or explicitly instructed you to submit directly without rewriting/asking. Agreeing to default generation settings is not consent to rewrite.

- **Optimize:** read [prompt optimization](references/happywan-pe.md), keep the agreed mode, settings and media roles, and show the proposed prompt before submission. Wait for approval of the proposed text unless the user explicitly authorized submitting the optimized version without review. If the user changes the brief while reviewing, recheck anything affected, not previously settled choices. Optimization does not itself authorize a paid task.
- **Use the original:** use the supplied creative prompt verbatim in `input.prompt`; never append or rewrite it silently. Keep settings and media bindings as separately agreed. For media-only generation where prompt text is optional, keep it absent unless the user explicitly asks to draft one. Do not treat silence or a cancelled confirmation as approval to optimize or submit.

**Optional settings:** preserve the user's stated choices, including `false`. Mention or ask about an unset option only when it affects the use case: `ratio=adaptive` (ask about portrait `9:16`, landscape `16:9`, or another ratio when the intended placement makes it important), `audio=true` (offer mute for a silent deliverable), `return_last_frame=false` (offer JPEG for shot continuity), `output_format=mp4` (offer `mov` if the workflow needs it), and `watermark=false` (mention if labeling is requested). For edit and extension, explain that ratio is fixed to `adaptive` if relevant; never ask the user to choose an unsupported ratio. If no optional setting needs discussion, use the API defaults without a separate confirmation round. A brief recap is enough when a consequential default should be visible.

## Build the request

After resolving the billing mode, core settings and any prompt choice, write UTF-8 JSON in a temporary user-authorized working location. Use the scope the user provided and quote local paths when executing shell commands. Keep credentials out of the file. Pass the original or approved optimized prompt as appropriate and preserve the confirmed order of every media item. Set `billing` explicitly (`pay-as-you-go` or `token-plan`), and set `reference_task_type`, `resolution`, and `duration` explicitly in the request with the confirmed or mode-fixed values; use an integer for `duration` and preserve explicit `false`. The API defaults in the table below do not bypass the confirmation rule.

Pay-as-you-go request (workspace ID and region required):

```json
{
  "billing": "pay-as-you-go",
  "workspace_id": "WORKSPACE_ID",
  "region": "cn-beijing",
  "model": "happywan-prime",
  "input": {"prompt": "A paper boat glides through a sunlit stream, slow tracking shot."},
  "parameters": {"reference_task_type": "auto", "resolution": "720P", "ratio": "16:9", "duration": 5}
}
```

Token Plan request (no workspace/region; `happywan` only; documented parameters only):

```json
{
  "billing": "token-plan",
  "model": "happywan",
  "input": {"prompt": "A paper boat glides through a sunlit stream, slow tracking shot."},
  "parameters": {"reference_task_type": "auto", "resolution": "720P", "ratio": "16:9", "duration": 5, "audio": true}
}
```

- `input.prompt`: up to 25,000 Unicode characters; `prompt` and nonempty `media` may coexist; at least one is required. For `edit` or `extend`, use a prompt expressing the intended action and extension direction when applicable. Do not add invented prompt rewrite, seed, negative prompt, FPS, or batch-size fields.
- `input.media`: ordered array of objects with `type` and `url`. Example: `{"type":"last_frame","url":"/absolute/path/to/ending.png"}`. Refer to assets in the prompt as image 1 / video 1 / audio 1 (图1 / 视频1 / 音频1); number each type independently.

| User intent | `reference_task_type` | Inputs |
| --- | --- | --- |
| Text-to-video | `auto` | Prompt only; omit `media`. |
| First-frame video | `auto` | One `first_frame`. |
| Last-frame video | `auto` | One `last_frame`; no first frame needed. |
| First-and-last-frame video | `auto` | One `first_frame` and one `last_frame`. |
| Multimodal reference | `reference` (or explicit `auto`) | Any combination of `reference_image`, `reference_video`, `reference_audio`, including audio only. |
| Video edit | `edit` | At least one `reference_video`; reference images and audio allowed. `ratio=adaptive`, `duration=-1`. |
| Video extension | `extend` | Reference video only; `ratio=adaptive`. Direction goes in the prompt. One-way returns just the new segment; two-way returns the whole clip. `duration` refers to the returned clip length; input and output video are metered separately. |

Do not mix keyframes with any reference type. The official extension parameter definition limits this mode to video, while a separate example section lists mixed media. This release follows the stricter definition pending verification; do not discard a user's extra references or claim mixed-media extension works.

### All eight generation parameters

| Field | Allowed values | Default |
| --- | --- | --- |
| `reference_task_type` | `auto`, `reference`, `edit`, `extend`; obey mode constraints above | `auto` |
| `resolution` | `480P`, `720P`, `1080P` | `1080P` |
| `ratio` | `adaptive`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16` | `adaptive` |
| `duration` | Integer `2`–`45`, or `-1` for smart duration | `-1` |
| `audio` | Boolean; `false` strips the output audio track | `true` |
| `return_last_frame` | Boolean; save a separately returned JPEG | `false` |
| `output_format` | `mp4` or `mov` | `mp4` |
| `watermark` | Boolean | `false` |

On Token Plan only the first five rows are documented and accepted (`reference_task_type`, `resolution`, `ratio`, `duration`, `audio`); `return_last_frame`, `output_format`, and `watermark` are rejected by `validate` in that mode. Omitting them is not a promise about server-side behavior — do not claim tail-frame, format, or watermark control on Token Plan.

### Media constraints

- Images: one of each keyframe or up to 50 reference images, up to 30 MB per image, 240–8,000 px per side, long-to-short side at most 8:1. JPEG/JPG, PNG, BMP, WebP, HEIC/HEIF, TIFF, GIF. Avoid transparency; keyframe GIF uses its first image.
- Videos: up to 10 references, each 2–45 s and 200 MB, total video duration ≤45 s. MP4/MOV, H.264/H.265 video, AAC/MP3 audio (MOV also PCM), 24–60 fps (average for VFR), 240–4,096 px per side, ratio ≤8:1.
- Audio: up to 10 references, each 2–45 s and 15 MB, total audio duration ≤45 s separately from video. WAV or MP3.
- Supply a public HTTP(S) URL or a valid Model Studio temporary `oss://` URL. Images/audio may use appropriate Base64 data URIs or user-authorized local paths. On pay-as-you-go, Beijing and Singapore can auto-upload local videos and images/audio larger than 5 MB; in other regions use a public or supported temporary URL for video, and prefer URLs for large media. Temporary uploads are bound to the same Alibaba Cloud account and exact model ID and last 48 hours. **On Token Plan there is no auto-upload**: local videos are rejected (provide a URL), and local/Base64 images or audio must be ≤5 MB (inlined). Never read or upload files outside the scope authorized by the user. Offline validation does not establish reachability, dimensions, media duration, encoding, or service availability.

## Validate, generate, and recover

```bash
python3 /path/to/happywan-video/happywan.py validate --request REQUEST_JSON
python3 /path/to/happywan-video/happywan.py submit --request REQUEST_JSON --output-dir OUTPUT_DIR --output-name SHOT_NAME
python3 /path/to/happywan-video/happywan.py status --workspace-id WORKSPACE_ID --region cn-beijing --task-id TASK_ID --wait --output-dir OUTPUT_DIR --output-name SHOT_NAME
python3 /path/to/happywan-video/happywan.py status --billing token-plan --task-id TASK_ID --wait --output-dir OUTPUT_DIR --output-name SHOT_NAME
```

- **Reference media pre-submission check (required).** Before `submit`, whenever `input.media` contains `reference_image`, `reference_video`, or `reference_audio` (including the source video of an edit or extend task), check every item against the limits below and report the result briefly. For local files verify what is locally measurable: count per type, file size (`stat`), and for video/audio the duration (`ffprobe` or equivalent). For URL-only media you cannot measure locally, state the applicable limits and that size/duration are unverified unless the user confirms them; do not claim they passed.

  | Type | Purpose | Limits |
  | --- | --- | --- |
  | `reference_image` | Appearance of characters, objects, or scenes | At most 50 images; ≤30 MB per image |
  | `reference_video` | Motion and camerawork; source input for edit/extend | At most 10 clips; each 2–45 s; total duration ≤45 s; ≤200 MB per file |
  | `reference_audio` | Voice/sound style | At most 10 clips; each 2–45 s; total duration ≤45 s; ≤15 MB per file |

  Video and audio totals are counted separately per type. If any check fails, do not submit: tell the user exactly which item and which limit, and ask them to replace, trim, compress, or drop items (only with their approval). Never silently discard, truncate, or transcode media to force a pass. Keyframe and format/dimension constraints in [Media constraints](#media-constraints) still apply. This check does not replace `validate` and never authorizes a paid submission by itself.
- Run `validate` first. Submit only when the user asks for generation; do not submit a paid test just to check configuration. Use the workspace output directory for final videos and JPEGs. Pass `--no-wait` only if the user wants the task ID first. `--poll-interval` defaults to 15 s; `--max-wait` defaults to 900 s. Track the initial JSON receipt and keep its `task_id` and billing context (`billing`, plus region and workspace ID for pay-as-you-go). Query, resume, and cancel with the same billing context as the submission: `--billing token-plan` for Token Plan tasks (no workspace/region), `--workspace-id`/`--region` for pay-as-you-go tasks.
- `PENDING`/`RUNNING` are not success. If waiting or downloading is interrupted, use `status --wait` or the returned `resume_args` with the same task ID. A missing submit receipt does not prove failure; use `list` to check before submitting again. `FAILED`, `CANCELED`, and `UNKNOWN` are not successful videos. Tasks and video URLs are available for about 24 h; download promptly.
- Use `status` without `--wait` for a read-only state check. `list` (pay-as-you-go only) accepts `--task-id`, `--start-time`, `--end-time` (`YYYYMMDDhhmmss`, at most 24 h apart), `--model-name`, `--status`, `--page-no`, `--page-size`; on Token Plan rely on recorded task IDs instead. For explicitly approved cancellation use `cancel --workspace-id WORKSPACE_ID --region REGION --task-id TASK_ID --confirm` (or `cancel --billing token-plan --task-id TASK_ID --confirm`); only a `PENDING` task is cancellable, and acceptance is not proof it reached `CANCELED`.
- On `phase=downloaded`, present only the confirmed local paths from `files` through the host file presentation capability. In the summary use the returned `usage.output_video_duration` (not `usage.duration`, which may include input video), `SR`, `ratio`, and output format when available. If an explicitly requested tail frame is missing from a successful response, say so. On download failure report the task ID and how to resume without resubmitting.

Official references: [HappyWan API](https://docs.bailian.console.aliyun.com/zh/model-studio/happywan-video-generation-api-reference.md), [Token Plan video integration](https://docs.bailian.console.aliyun.com/zh/model-studio/token-plan-video-generation.md), [temporary uploads](https://docs.bailian.console.aliyun.com/zh/model-studio/get-temporary-file-url.md), [asynchronous task management](https://docs.bailian.console.aliyun.com/zh/model-studio/manage-asynchronous-tasks.md).
