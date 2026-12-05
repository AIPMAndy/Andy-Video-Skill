# Andy Digital Human Studio v0.1 · 本人数字分身

**Status: offline preproduction and asset preflight. Not a functioning voice-cloning/avatar renderer.**
本模块随 Andy Video Director 分发；不是新增已验证的独立 Skill，不增加 13 个本地 Skills 或 30 个引擎索引的数量。

## V0.1 用户需求

- 本人形象、本人授权声音克隆、9:16（1080×1920，30 fps 目标）。
- 默认 30 秒，支持 15–60 秒目标。中文口播切段和视觉编排采用估计时间，真实语音生成后必须重新对齐。
- 不联网、不安装依赖、不使用付费生成；任何生成后端需单独验证、授权。程序没有 API 调用、下载、上传或生成接口。
- 私有素材仅保存在本地项目，绝不能提交到公开 GitHub；不要在共享日志中发布文案、授权素材或其路径。
- 仅支持本人形象及本人声音。授权声明是用户填写的记录，不是身份识别或法律授权认证。公开发布需 AI 标识、平台规则审核及单独确认。

## 快速开始（Python 3.9+，只使用标准库）

从仓库根目录运行：

    python3 00-orchestration/andy-video-director/director.py plan --request "用我本人的数字分身做30秒竖屏口播，克隆我的声音" --offline
    python3 00-orchestration/andy-video-director/studio.py init --project "$HOME/andy-digital-human-private"

在本机私有目录放置本人肖像 JPEG/PNG 和本人录制的 WAV。默认文件名为 assets/portrait.jpg、assets/voice.wav；可修改 brief.json 中的相对路径。WAV 预检要求至少 5 秒、16 kHz、16-bit PCM，单声道或双声道；这只是初始输入规范，不保证任何模型能得到好声音。编辑 brief.json 中的 script，只有本人确认相应权限后才设置四项 consent 为 true。network_allowed 必须保持 false，budget_cents 必须为整数 0。

    python3 00-orchestration/andy-video-director/studio.py preflight --brief "$HOME/andy-digital-human-private/brief.json"
    python3 00-orchestration/andy-video-director/studio.py plan --brief "$HOME/andy-digital-human-private/brief.json"

init 拒绝覆盖现有项目，并生成防误提交的 .gitignore（不是加密或权限隔离；仍须避免 git add -f）。建议在仓库之外建私有目录。
preflight 检查授权、配置、相对路径/符号链接越界、JPEG/PNG 文件头、PCM 结构和本机二进制存在性；不证明图片可完整解码、人像身份、录音质量或口型效果。
plan 输出分镜 JSON：每段估计不超过 12 秒，轮换主播全屏和可选真实证据小窗，字幕时间标记为 pending_measured_audio。安全区为内部保守设计值，不是任何平台官方保证。没有事实证据时不自动虚构画面。时间是估算，不能作为最终字幕时间戳。
退出码 2 表示阻断或输入错误；退出码 0 表示初始化成功或输入预检通过，**绝不表示已生成视频**。即使输入通过，generation_ready=false、rendered=false，后端未实现。

## 生产路线与验收门槛

| 阶段 | 目标 | 当前状态 |
|---|---|---|
| P0 | 私有项目、授权、零费用预检、分镜 | 本模块实现；仅合成测试数据验证 |
| P1 | 可替换的本人授权 TTS 与音频驱动口型引擎，优先评估本地执行 | 待实现；核验硬件、许可证、权重、音质、生成成本 |
| P2 | 真实语音时间戳、字幕、真实证据卡、红色品牌包装、9:16 渲染 | 待实现；复用现有 Director / FFmpeg / 已获授权渲染器 |
| P3 | 真实视频播放、音画同步检查、最多三轮择优迭代、输出 MP4/SRT/封面/工程/报告 | 待实现；通过人工审核后才公开 |

先做 10 秒代表性真实样片验证身份与口型，再制作 30 秒完整视频。不得将普通驱动视频的人像动画误称为音频驱动口型。未确认外部成本不得请求付费接口，未确认具体传输对象不得上传人脸、声音或文案。任何第三方代码/模型/媒体须独立核对授权。

## 研究参考（不引入第三方代码）

- [Digital Human Koubo](https://github.com/andyhuo520/digital-human-koubo)：研究分段、包装与质检；MIT 只覆盖相应代码文档，人物素材及服务另有条款。
- [SeeCut](https://github.com/YeJe-cpu/SeeCut)：仅参考质量评估理念，不复制其非商业许可证代码，不将该项目用于商业生产。
- 本次不依赖 Renoise、HeyGen 或上述项目；未安装第三方软件。

## Tests

    python3 -m unittest discover -s 00-orchestration/andy-video-director -p test_studio.py -v
    python3 -m unittest discover -s 00-orchestration/andy-video-director/tests -v

测试仅用临时合成文件，不含真实人脸或人声，不触发推理、联网或付费。

## 星觉品牌审片台 · Andy Editorial Desk

品牌原则：红色强调、黑白灰底、苹果式留白、内容优先；以「正确的非共识」为选题起点，按钩子 → 真实证据 → 核心机制 → 行动入口组织，角色由编辑人工确认。视频中优先使用本人真实案例、真实界面、可追溯来源；禁止伪造证据、夸张收益和无意义特效。行动入口自然连接相关开源项目或服务；官网 metaver.vip、GitHub AIPMAndy、微信 AIPMAndy 为品牌默认信息。人脸、声音不写进公开仓库。

从已初始化的私有目录导出离线审片页：

    python3 00-orchestration/andy-video-director/studio_review.py --brief "$HOME/andy-digital-human-private/brief.json"

生成同目录 review.html；直接在浏览器打开，无需网络、浏览器插件或外部资源。即使输入未通过，也可查看阻断原因与有效文案的分镜；退出码仍为 2。文件已存在时拒绝覆盖；人工移走旧版后可重新导出。页面不嵌入人脸或声音，但含私人文案，仍不得公开提交。

可在 brief.json 中额外填写 editorial 对象，按字符串镜头 ID 记录 role（钩子/真实证据/核心机制/行动入口）、headline、source。source 仅为备注，必须人工核验；角色只是编辑建议，时间为估算，版式预览不是数字人成片。页面上的人工审核复选框不持久化，不代表许可或质量证明。

    python3 -m unittest discover -s 00-orchestration/andy-video-director -p test_studio_review.py -v

本模块只使用 Python 标准库，不触发生成、上传、付费或安装。真正渲染器和模型后端仍待授权与验证。
