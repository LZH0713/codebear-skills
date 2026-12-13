---
name: viral-product-video
description: 跨品类商品真实推广视频全自动产线（爆款复刻商拍 + 口播 UGC 产线）：给任意独立站商品链接或实拍图（裙子、椅子、床边柜、灯具、化妆镜等），严格按「核验真实商品与实拍排雷 → 检索同款高播爆款并验图选片 → yt-dlp 下载逐秒抽帧与三级台词转写 → Audio-First 单母带口播配音与 0 算力动态预演 → muse2api 关键帧+音频驱动对口型单镜试拍与全量质检 → 口播优先四轨混音（BGM 自动闪避+零版权音效）+ 安全区动态字幕 + 三比例静图交付」闭环产出可投流成品。支持纯视觉、L1 画外音口播（VO）、L2 混合口播（0–3s 出镜对口型钩子 + 中段 VO 实演）与 L3 全程对口型口播。凡用户给一个商品链接/SKU 要求"分析生成推广视频"、"复刻爆款口播带货视频"、"人货同框口播广告"、"用 muse2api 出带配音/对口型的商品视频"时使用。
---

# 爆款复刻商拍 & 口播产线（viral-product-video）

面向任意独立站商品（服饰、家具、家居、美妆工具、灯具等）的**端到端真实商品推广视频流水线**，同时覆盖纯视觉爆款复刻与 **UGC 口播带货复刻**。核心原则：

1. **严格按实际商品走，绝不套固定品类模板**：先查清当前商品的真实外形、卖点、价格与“没有的功能”，再找该形态的真实爆款原片拆解。
2. **先看真片再复刻，绝不凭标题脑补**：爆款视频必须下载后逐秒抽帧看画面并转写原片台词，1:1 复刻其运镜、语速节奏与情绪曲线。
3. **人货同框先在图片阶段锁死商品**：绝不让生视频模型同时自由发挥“画准商品 + 空间物理 + 动作”，全部在 `muse-image` 关键帧阶段肉眼过关后，才进 `muse-video`。
4. **口播遵循「Audio-First 单母带回贴铁律」**：
   - **先生成统一音色主音轨，再反推每镜时长与切段驱动口型**，绝不让 5s 分镜各自生成声音导致跨镜音色/环境混响跳变；
   - 每个 `lip_sync: true` 镜头音频槽位严格控制在 **`≤ 4.6s`**（留出安全余量适配 `muse-video` 5s 上限），剪辑截点锁死 `ss = 0.0` 保证帧级同步；
   - 成片阶段统一用干净的 `assets/vo/master_vo.wav` 回贴替换视频原生重采样音频，并开启 BGM 自动闪避（sidechain ducking）。
5. **实证优先、零虚假宣称**：每一条口播台词与字幕必须有商品页原文支撑（`claims_basis`），错图与图文矛盾宣称一律剔除。

---

## 4 种口播/呈现模式（按爆款形态选型）

| 模式 (`spoken_mode`) | 适用场景 | 做法与风控要点 |
|---|---|---|
| `visual_only` | 纯美学展示 / 极简高完播片 | 无口播人声；靠 BGM + 交互音效 + 安全区短字幕推进 |
| `voiceover`（**L1 · 画外音口播，纯 `muse2api` 闭环首选**） | 强卖点讲解、零穿帮快出片 | 全程单音色自然旁白 + 人货示范画面（人物看镜子/操作商品，不盯镜头微张嘴），最稳、零口型穿帮 |
| `hybrid_ugc`（**L2 · 混合口播**） | 欧美 TikTok / Meta Reels 高转化 UGC | **0–3s（S1）`lip_sync: true` 出镜对镜头说痛点钩子**，3–15s（S2..Sn）转同音色画外音 + 产品实演；**实测提示：`muse-video` 传 `audios` 仅贴音轨、唇动幅度极弱，真对口型需把 `K1`（或 `S1.mp4`）+ `assets/vo/S1_lipsync.mp3` 过一层专用口型引擎（如 MuseTalk / HeyGen / Hedra / Sync Labs / Kling Lip-Sync）后放回 `renders/v1/S1.mp4` 进 Stage 5** |
| `full_talking_head`（**L3 · 全程对口型**） | 强人设种草/测评口播 | 全片按 `≤ 4.2s` 完整语义句切分，每镜走「单一 TTS 母带切段 + 专用对口型引擎」生成，成片由 `assemble_video.py` 统一回贴 `master_vo.wav` |

---

## 6 步标准流水线（每步带硬门禁）

### Stage 0：商品核验与实拍排雷
1. 拉取目标商品页（JSON-LD + 正文规格 + FAQ + 价格 + 运费/质保政策），下载商品画廊全部图片至 `投流素材/<campaign>/assets/src/`。
2. **必须用 `read_file` 逐张查看下载的商品图**：
   - 核对真实外观细节（配色、部件数量、材质、按键/接口位置）；
   - **剔除混入画廊的错图/图文矛盾宣称**（例如某型号对比图错标 `10X Magnification` 或 `360° Arm`，而正文规格与实拍结构并未包含——未向用户核实前严禁写进口播台词和字幕）；
   - 建立两张表：**允许宣称清单**（带原文依据 `claims_basis`）+ **严禁编造红线**；
   - **单一配色锁定**：单条视频从头到尾只用 1 个配色，严禁跨镜换色。

### Stage 1：同款高播爆款检索与验图选片（Gate 1 停在用户面前）
1. 用 `scripts/find_viral_yt.py` 按当前商品的**具体形态关键词**检索 YouTube / Shorts 高播放短视频（`< 90s` 优先），脚本会自动拉取真实播放量、时长、作者、描述，并拼出 2×3 缩略图质检图 `candidates_sheet.png`：
   ```bash
   python3 <skill_dir>/scripts/find_viral_yt.py \
     --queries "extendable makeup mirror #shorts" "lighted tabletop makeup mirror #shorts" \
     --out 投流素材/<campaign>/viral_candidates
   ```
2. **必须用 `read_file` 查看 `candidates_sheet.png` 过滤形态不符的错款**。
3. 列出 3–5 条已核验同款高播视频（含真实播放量、时长、链接、是否含口播及推荐理由），**停下让用户拍板选 1 条**（或由用户提供自己刷到的 TikTok/IG/YouTube 链接）。
4. **双轨兜底规则**：若某个冷门细分形态全网没有大爆款（如 8 寸桌面圆镜最高仅 35K），如实告知用户，采用「同款实证结构 + 跨形态借 0–3s 口播/情绪钩子」双轨法，但画面严守我方商品真实使用场景。

### Stage 2：下载原片、逐秒抽帧与三级口播台词转写
1. 用 `scripts/analyze_viral.py` 下载选中的原片，自动生成 1fps 拼图 `timeline_sheet.png`、音轨 `audio.wav` 以及**三级降级带时间戳转写**（优先零依赖拉取原片字幕 → 本地 `faster-whisper`/`whisper` → OpenAI 兼容 Whisper API），输出 `transcript.json`、`transcript.srt`、`transcript.txt` 与语速诊断（WPM / 中文字每秒 / 0–3s 口播钩子）：
   ```bash
   python3 <skill_dir>/scripts/analyze_viral.py \
     --input "<用户选中的链接或本地mp4>" \
     --sku "<listing.md路径>" \
     --out 投流素材/<campaign>/ref \
     --spoken-mode hybrid_ugc --skip-llm
   ```
2. **必须用 `read_file` 逐帧查看 `timeline_sheet.png` 并对照 `transcript.txt`**，输出 `viral_breakdown.md`，严格拆清 7 维：
   - 呈现形式（纯视觉 / L1 画外音 VO / L2 混合口播 UGC / L3 全程口播）；
   - 0–3s 视觉 + 口播双钩子；
   - 情绪痛点与爽点落点；
   - **逐拍真实时间轴**（每拍起止秒数、精确机位/运镜方向、原片台词、商品占比、转场方式）；
   - **口播语速与停顿节奏**（美区黄金语速 `155–185 WPM`，中文约 `4.2–5.0 字/秒`）；
   - 爆火底层归因与 AI 复刻防穿帮拆解；
   - 1:1 复刻到我方商品的口播映射表（每句附 `claims_basis`，严格控字数使单镜 `≤ 4.2s`）。

### Stage 3：写 `shots.json` → 音轨先行（Audio-First）→ 0 算力动态预演
参考模板：[examples/spoken_hybrid_shots.example.json](examples/spoken_hybrid_shots.example.json)。

1. **编写 `shots.json`**：
   - 在顶层声明 `spoken_mode`、`voiceover`（`provider`: `edge` / `openai` / `elevenlabs` / `local` / `macos_say`；`voice`；`rate`；`gap_ms`；`target_lufs: -16`）与 `assembly`（字幕 Y 坐标、结尾价格 `cta_card`、BGM 路径）；
   - 在每个 `shot` 写清：`lip_sync`（`true`/`false`）、`spoken_text`、`subtitle_chunks`（每屏 3–5 英文词或 8–12 中文字）、`sfx`（`click`/`glow`/`slide`/`whoosh`/`none`）、`transition_out`（`hard`/`black`/`flash`）、`claims_basis`。
   - **Prompt 铁律**：
     - 每镜 **只做 1 个单一连续动作**，尾缀 `Single continuous motion, no text, no watermark`；
     - `lip_sync: true` 镜头：人物自然面朝镜头（或 3/4 视角看向镜头），商品稳放在身旁台面，**手部仅做轻微自然指示，不做大幅遮挡嘴部或拆装动作**，确保口型与商品双稳定；
     - **锚定主场景防漂移**：`K2..Kn` 尽量直接锚定 `[K1, 真实商品图]`；涉及镜子/屏幕时显式写清 3/4 空间关系并锁死窗光与背景时段。
2. **Stage 3A · 音轨先行生成与 5s 门禁校验**：
   ```bash
   python3 <skill_dir>/scripts/build_voiceover.py --doc shots.json --sync-shots
   ```
   - 脚本自动完成首尾静音裁剪（保留句中自然停顿）、`-16 LUFS` 响度归一、输出单一连续母带 `assets/vo/master_vo.wav`、各镜对口型切片 `assets/vo/<sid>_lipsync.mp3` 与 `vo_manifest.json`，并自动回写 `shots.json` 的 `audio` 与 `expected_duration`。
   - **硬门禁**：若任一 `lip_sync: true` 镜头触发 `LIP-SYNC OVERFLOW`（超过 `4.65s`），必须先精简台词或调快 `rate` 重跑，**超长台词绝不硬喂 5s 视频模型**！
3. **Stage 3B · 0 视频算力动态口播预演（强烈推荐）**：
   在花 `muse-video` 算力前，直接用关键帧（或实拍图）3 秒合成带完整口播、字幕、BGM 闪避与音效的动态预览片：
   ```bash
   python3 <skill_dir>/scripts/assemble_video.py \
     --doc shots.json --preview-from-keyframes \
     --out final/preview_animatic_916.mp4 --skip-extras
   ```
   试听节奏、检查 `final/qa_final_sheet.png` 字幕安全区确认无误后再进生视频阶段！

### Stage 4：`muse2api` 关键帧 → 对口型单镜试拍 → 全量分镜与密集质检
1. **前置配置**：工作目录放 `.muse.env`（`MUSE_BASE=...` / `MUSE_KEY=m2a_...`，如需商业 TTS 也可放 `OPENAI_API_KEY` / `ELEVENLABS_API_KEY`），**确保 `*.env` 与 `.muse.env` 在 `.gitignore` 中，绝不入库**。
2. **Stage 4A · 生成关键帧并逐张肉眼质检**：
   ```bash
   python3 <skill_dir>/scripts/run_muse.py --stage keyframes --ids K1 --retries 2
   python3 <skill_dir>/scripts/run_muse.py --stage keyframes --ids K2,K3,K4 --workers 2 --retries 2
   ```
   - **硬门禁**：必须 `read_file` 看每一张关键帧！检查商品外形/配色/部件数零畸变、空间物理与手部自然、背景时段与服装一致。不合格的关键帧绝不喂给视频模型。
3. **Stage 4B · 先载荷自检，再单镜试拍对口型（L2/L3 必做）**：
   ```bash
   python3 <skill_dir>/scripts/run_muse.py --stage videos --ids all --dry-run
   python3 <skill_dir>/scripts/run_muse.py --stage videos --lip-sync-only --retries 2 --tag pilot
   python3 <skill_dir>/scripts/render_qa_sheet.py --dir renders/pilot --doc shots.json
   ```
   - 用 `read_file` 查看 `renders/pilot/qa_sheet_all.png` 与 `renders/pilot/qa/` 下的 6 帧密集口型抽帧，验证你当前 `muse2api` 后端对 `audios` 的口型同步度与表情自然度；确认过关后再跑全量：
   ```bash
   python3 <skill_dir>/scripts/run_muse.py --stage videos --ids all --workers 2 --retries 2 --tag v1
   python3 <skill_dir>/scripts/render_qa_sheet.py --dir renders/v1 --doc shots.json
   ```
   - **硬门禁**：必须 `read_file` 查看 `renders/v1/qa_sheet_all.png`（带 `[LIP-SYNC]` / `[VO]` 标签与期望槽位时间窗高亮）：检查商品是否融化、手部/嘴型是否畸变，并标定各镜最佳截点 `cut: [ss, end]`（注意：`lip_sync: true` 镜头始终保持 `ss = 0.0`）。

### Stage 5：口播优先精剪成片、四轨混音与完整投放素材包交付
直接运行 `scripts/assemble_video.py` 一键出片：
```bash
python3 <skill_dir>/scripts/assemble_video.py \
  --doc shots.json --renders renders/v1 \
  --bgm assets/bgm/commercial_track.mp3
```
脚本内置以下成片红线规范：
- **画质与零漂移转场**：Lanczos 统一升至 `1080×1920 30fps` + 轻度锐化（`unsharp=5:5:0.45`）；最多 3 种克制转场（硬切 `hard`、`0.20s` 切黑 `black`、`0.22s` 闪白 `flash`），全部居中于切点做到 **0ms 音画漂移**。
- **四轨口播优先混音（商用合规永久红线）**：
  1. **主口播人声轨**：统一回贴 `assets/vo/master_vo.wav`（`-16 LUFS`），全片音色/环境声 100% 一致；
  2. **商用 BGM + 自动闪避**：仅限免署名可商用曲（Pixabay Content License / Mixkit 等，禁用 CC-BY）；有人声时 `sidechaincompress` 自动压低让位人声，无声/结尾定帧自然抬回，开头淡入 `0.35s`、结尾淡出 `1.0s`；
  3. **交互音效本地代码合成**：`click`（触控键）、`glow`（亮灯/切色温）、`slide`（金属伸缩杆）、`whoosh`（闪白过渡），100% 零版权，精准对齐动作/转场点；
  4. **防爆音母带限幅**：`alimiter=limit=0.95`，导出 AAC `192k 48kHz`。
- **安全区动态字幕（2× 超采样 PIL PNG + RGBA 独立透明层，零锯齿、零花字）**：
  - 随口播时间戳自动按短句/词块切换（中英文自动择优粗体字体），严格落在 Meta Reels 9:16 安全区（顶部 ≥220px，底部 ≥420px，即 `y_bottom ≤ 1500px`）；
  - 与结尾 CTA 价格卡片（价格大字 `84px` + 政策信任条 `28–33px`）自动防重叠。
- **标准交付包（缺一不可）**：
  1. `final/ad_<SKU>_<angle>_916.mp4`（终版成片，`ffprobe` 自动核验码率/时长/音画流）；
  2. `final/qa_final_sheet.png`（12 帧终审验收拼图，带绿线标示 `y=1500` Meta 安全底线，**交付前必须 `read_file` 终审确认无遮挡、无错字**）；
  3. `covers/`（4 张 `1080×1920` Reels/Shorts 封面）；
  4. `images/`（`static-11.png`、`static-45.png`、`static-916.png` 同角度对照静态测试图）；
  5. `copy.md`（Meta Primary Text ×3 + Headline ×3 + Description ×2，全有官网依据）；
  6. `asset-pack.md`（全文件映射表 + TTS 音色/BGM 商用授权记录 + Meta AI 媒体申报提醒）。

---

## `muse2api` 网关实战排坑表（已封装进 `scripts/run_muse.py`）

1. **HTTP `202 Accepted`**：`/v1/images/generations` 开 `async: true` 与 `/v1/videos` 均可能返回 `202`，客户端接受 `code in (200, 201, 202)`。
2. **完成状态字段是 `"completed"`**：轮询同时兼容 `{"completed", "succeeded", "done"}`。
3. **媒体 URL 是相对路径**：回包 `result.url` / `video.url` 形如 `/v1/media/xxx.mp4`，需拼接 `MUSE_BASE`，且 `/v1/media/*` 无需鉴权。
4. **偶发上游异常自动重试**：`run_muse.py` 内置提交/生成重试（`--retries 2`）+ 下载 3 次重试 + 并发控流（建议 `--workers 2`）。
5. **输出分辨率归一化**：`assemble_video.py` 统一归一化到 `1080×1920 30fps`。
6. **受管 Python 环境与路径探测**：macOS Homebrew Python 3.12 为 PEP 668 受管环境，建议在项目目录建 `.venv` 安装 `edge-tts` / `faster-whisper`；所有脚本均自动探测 `PATH`、`.venv/bin`、`site.getuserbase()/bin` 与 `~/.local/bin`。
7. **`muse-video` 实测口型与地区池边界**：实测表明向 `muse-video` 传 `audios` 会保留配音轨但**不会驱动逐音节精准唇动**（真对口型需接专用 lip-sync 引擎处理 `S1`）；另外若账号池混入大量非视频支持地区账号，会高频返回“当前账号所在国家/地区不支持视频生成”，需在网关侧清理/隔离受限账号后再跑批量视频。

---

## 随包工具脚本（`<skill_dir>/scripts/`）

| 脚本 | 用途 |
|---|---|
| `find_viral_yt.py` | 按关键词检索 YouTube / Shorts 高播短视频、拉真实播放量与描述，生成 2×3 缩略图拼图筛错款 |
| `analyze_viral.py` | `yt-dlp` 下载爆款原片 + 1fps 抽帧拼图 + 三级自动降级台词转写（YouTube 字幕 / Whisper / API）+ 口播语速与 0–3s 钩子诊断 |
| `build_voiceover.py` | Audio-First 单母带配音器：支持 `edge` / `openai` / `elevenlabs` / `local` / `macos_say`，自动裁静音、`-16 LUFS` 归一、5s 对口型超长预警、输出 `master_vo.wav` 与 `vo_manifest.json` 并同步 `shots.json` |
| `run_muse.py` | 驱动 `muse2api` 生成多图锚定关键帧与音频驱动/纯视觉分镜视频，支持 `--dry-run` 校验与 `--lip-sync-only` 单镜试拍 |
| `render_qa_sheet.py` | 对分镜 MP4 密集抽 5 帧生成质检拼图，自动标注 `[LIP-SYNC]` / `[VO]`、音轨存在状态与期望槽位时间窗 |
| `assemble_video.py` | Stage 5 口播优先成片器：支持 `--preview-from-keyframes` 0 算力动态预演、零漂移转场、四轨混音（BGM 自动闪避 + 零版权合成音效）、2× 超采样安全区动态字幕、结尾 CTA 卡与全套交付物导出 |
