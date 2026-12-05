# Andy Digital Human Studio · 本人数字分身本地流程

本模块随 Andy Video Director 分发。已支持本人素材预检、分镜、实测时间轴、竖屏合成、媒体质检和批处理。声音克隆和音频驱动口型待在获授权设备上接入及验收。当前渲染证据来自非个人合成夹具。

## 开工前

从仓库根目录运行以下命令。Python 3.9+ 的标准库负责预检和计划。合成使用 PATH 上已有的 FFmpeg 和 FFprobe。本机能力检查会列出缺失项。

~~~sh
studio=00-orchestration/andy-video-director/studio.py
project="$HOME/andy-digital-human-private"
python3 "$studio" doctor
python3 "$studio" init --project "$project"
~~~

把本人肖像及本人录制的声音放进仓库外的私有项目目录。默认文件名为 `assets/portrait.jpg` 和 `assets/voice.wav`。声音参考要求至少 5 秒、16 kHz、16-bit PCM WAV，支持单声道或双声道。在 `brief.json` 填写文案，只有本人确认相应权限后才设置四项 `consent`。保持 `network_allowed=false`、`budget_cents=0`。授权字段记录用户声明，身份和录音质量由本人确认。私有素材、文案和输出留在本机。

~~~sh
python3 "$studio" preflight --brief "$project/brief.json"
python3 "$studio" plan --brief "$project/brief.json"
~~~

`preflight` 检查授权、路径、图片文件头和声音参考结构。`plan` 的分镜时间为估算。最终字幕使用实际旁白的时间戳。

## 从已准备的素材生成候选片

先用本人授权、已验证可离线运行的后端生成最终旁白，再用同一份旁白驱动本人画面口型。把本地导出的 `narration.wav`、`presenter.mp4` 和可用的授权证据片段放进项目。用播放器或现有编辑器记录字幕时间和切点。证据片段对应哪句文案，由编辑核对后写入剪辑清单。

在项目内创建 `edit.json`。以下示例使用 10 秒旁白，第二个镜头从输出的 4 秒开始。时间单位为毫秒。

~~~json
{
  "narration": "assets/narration.wav",
  "cuts": [
    {"at_ms": 0, "source_ms": 0, "video": "assets/presenter.mp4"},
    {"at_ms": 4000, "source_ms": 200, "video": "assets/evidence.mp4"}
  ],
  "captions": [
    {"start_ms": 100, "end_ms": 3600, "text": "先看我在产品里的实际操作。"},
    {"start_ms": 4100, "end_ms": 9600, "text": "这个界面展示刚才操作后的结果。"}
  ]
}
~~~

- 旁白使用 1–60 秒、至少 16 kHz 的 16-bit PCM WAV。视频输入可为 MP4 或 MOV。用连续的数字人画面制作多个镜头时，依次指定相应的 `source_ms`，让源画面跟随同一份旁白。
- 第一个切点从 0 开始。后续切点换算到最近的 30 fps 帧，按顺序排列。每个素材须覆盖分配给它的帧数。
- 字幕可留空档，时间不得重叠或超出旁白。保留原文和单个换行，使用 UTF-8。

~~~sh
python3 "$studio" timeline --brief "$project/brief.json" --edit edit.json
python3 "$studio" render --brief "$project/brief.json" --edit edit.json --out preview-01
~~~

`preview-01` 中包含 `candidate.mp4`、`captions.srt`、`timeline.json` 和 `result.json`。视频规格为 1080×1920、30 fps、H.264/AAC，并含可切换的字幕轨。未满竖屏的镜头按比例缩放并补边。工具核对帧数、音视频起点和时长、字幕包时间，并完整解码音视频。通过后才交付候选目录。已存在的输出目录应使用新名字。`result.json` 的 `release_ready` 保持为 `false`，本人审核身份、音质、口型、字幕、安全区和 AI 标识后再决定发布。

## 批处理

在项目的共同父目录创建私有 `queue.json`。`brief` 相对清单目录，`edit` 相对对应的 brief 目录。`id` 是各项目中的新输出目录名，每个批次内唯一。

~~~json
{
  "jobs": [
    {"id": "preview-01", "brief": "episode-01/brief.json", "edit": "edit.json"},
    {"id": "preview-02", "brief": "episode-02/brief.json", "edit": "edit.json"}
  ]
}
~~~

~~~sh
python3 "$studio" batch --manifest "$HOME/andy-digital-human-private/queue.json"
~~~

批次按顺序执行，每项都经过独立预检与质检。某项失败时继续处理其余项目。退出码 2 表示有阻断或失败，逐项结果随 JSON 返回。成功目录保留，修复后可仅重跑失败项。

## 免费资源预检与本人验收

| 环节 | 可用证据 | 下一步 |
|---|---|---|
| 竖屏剪辑、字幕和输出 | 现有 FFmpeg / FFprobe 可用。Mac arm64 上用 8.0.1 跑过合成夹具 | 在计划使用的设备运行 `doctor` |
| 中文本人声音 | [OpenVoice V2](https://github.com/myshell-ai/OpenVoice#license) 上游标明支持中文、MIT 许可 | 核对已授权运行环境、具体权重和基础 TTS 的许可，实机验证 |
| 音频驱动口型 | [MuseTalk](https://github.com/TMElyralab/MuseTalk#disclaimerlicense) 有 MIT 代码。官方路线推荐 CUDA，另列出依赖权重及 HDTF 商用核对条件 | 找到可在目标机离线运行且许可覆盖用途的后端，实机验证 |

先在 Andy 认可的设备上验证一段 10 秒本人样片。按同一份实际旁白检查声音相似度、口型、画面边缘和字幕，再决定是否扩展到完整视频。工具预检与合成不会调用生成服务，也不会安装依赖或下载权重。

## 本地测试

~~~sh
python3 -m unittest discover -s 00-orchestration/andy-video-director -p 'test_studio*.py' -v
python3 -m unittest discover -s 00-orchestration/andy-video-director/tests -v
bash scripts/verify.sh
~~~

合成测试使用色块、静音 WAV 和测试字幕，产物用于媒体质检。缺少已有 FFmpeg 或 FFprobe 时，合成用例标记为跳过。项目采用 [MIT 许可](../../LICENSE)。

AI 酋长 Andy / 星觉科技 · [GitHub](https://github.com/AIPMAndy) · [个人官网](https://metaver.vip/) · [服务官网](https://www.a6no1.cn/)

## 星觉品牌审片台 · Andy Editorial Desk

品牌原则：红色强调、黑白灰底、苹果式留白、内容优先；以「正确的非共识」为选题起点，按钩子 → 真实证据 → 核心机制 → 行动入口组织，角色由编辑人工确认。视频中优先使用本人真实案例、真实界面、可追溯来源；禁止伪造证据、夸张收益和无意义特效。行动入口自然连接相关开源项目或服务；官网 metaver.vip、GitHub AIPMAndy、微信 AIPMAndy 为品牌默认信息。人脸、声音不写进公开仓库。

从已初始化的私有目录导出离线审片页：

    python3 00-orchestration/andy-video-director/studio_review.py --brief "$HOME/andy-digital-human-private/brief.json"

生成同目录 review.html；直接在浏览器打开，无需网络、浏览器插件或外部资源。即使输入未通过，也可查看阻断原因与有效文案的分镜；退出码仍为 2。文件已存在时拒绝覆盖；人工移走旧版后可重新导出。页面不嵌入人脸或声音，但含私人文案，仍不得公开提交。

可在 brief.json 中额外填写 editorial 对象，按字符串镜头 ID 记录 role（钩子/真实证据/核心机制/行动入口）、headline、source。source 仅为备注，必须人工核验；角色只是编辑建议，时间为估算，版式预览不是数字人成片。页面上的人工审核复选框不持久化，不代表许可或质量证明。

    python3 -m unittest discover -s 00-orchestration/andy-video-director -p test_studio_review.py -v

审片页由 Python 标准库生成。视频合成和模型授权按上面的流程核验。
