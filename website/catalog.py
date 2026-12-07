"""Public evidence and original workflows used by the official site."""

REPO = "https://github.com/AIPMAndy/Andy-Video-Skill"
REV = "b3396579a613dc96144c4ed662674f08cfa2e485"
BLOB = f"{REPO}/blob/{REV}/"
DIRECTOR = "00-orchestration/andy-video-director/"
MANIM = "01-programmatic-animation/andy-manim-video/"
P5 = "01-programmatic-animation/andy-p5js/"
GEMINI = "https://github.com/AIPMAndy/Gemini-Canvas-Video-Kit"
GEMINI_DEMO = "https://aipmandy.github.io/Gemini-Canvas-Video-Kit/examples/launch-showcase.html"
PERSONAL = "https://metaver.vip/"
COMPANY = "https://www.a6no1.cn/"
GITHUB = "https://github.com/AIPMAndy"
WECHAT = "AIPMAndy"

CATEGORIES = [
    ("director", "视频编排"),
    ("animation", "程序动画"),
    ("recording", "录屏剪辑"),
    ("code", "代码出片"),
    ("planning", "脚本策划"),
    ("style", "风格动效"),
]

# Category, repository Skill, display name, stack or approach, use, public entry.
SKILLS = [
    ("director", "andy-video-director", "视频导演", "Python",
     "根据目标选工作流，检查环境，并为执行人员交接分镜和验收记录。", DIRECTOR + "SKILL.md"),
    ("animation", "andy-manim-video", "数学与概念动画", "Python · Manim",
     "用位置、颜色和公式的变化解释抽象概念，适合教学和技术解说。", MANIM + "SKILL.md"),
    ("animation", "andy-p5js", "生成式粒子动效", "JavaScript · p5.js",
     "把粒子或生成艺术做成浏览器预览，再录制授权画面。", P5 + "skill.md"),
    ("animation", "andy-liquid", "液态金属动效", "React · Three.js",
     "为标题、品牌字标或转场制作实时 3D 材质和辉光。", "01-programmatic-animation/andy-liquid/SKILL.md"),
    ("animation", "text-rain-generator", "文字雨", "Canvas · JavaScript",
     "把指定字符写入可控制密度、速度与颜色的画布动效。", "01-programmatic-animation/text-rain-generator/SKILL.md"),
    ("recording", "andy-screencast-to-viral", "长录屏剪短片", "Python · FFmpeg",
     "给录屏转写、标出信息密度高的片段，再导出适配目标画幅的剪辑。", "02-recording-to-video/andy-screencast-to-viral/SKILL.md"),
    ("code", "react-video", "React 组件转 MP4", "React · Playwright · FFmpeg",
     "将组件或者结构化知识卡放进浏览器录制和转码流程。", "03-code-to-video/react-video/skill.md"),
    ("code", "react-content-generator", "知识页面生成器", "React · Tailwind CSS",
     "把讲稿拆成卡片、结构图与网页画面，可用作讲解素材。", "03-code-to-video/react-content-generator/SKILL.md"),
    ("code", "ai-video-producer", "AI 视频制片", "Node.js · Playwright",
     "按镜头规划解说视频，准备网页画面、录制与合成的执行步骤。", "03-code-to-video/ai-video-producer/SKILL.md"),
    ("planning", "dbs-script-flow", "口播结构审阅", "文稿诊断",
     "标出开头、论点和转场的断点，给出可读、可讲的修改意见。", "04-script-and-planning/dbs-script-flow/SKILL.md"),
    ("planning", "duizhaochao-script-generator", "对照式脚本", "创作模板",
     "围绕两种做法、前后变化或不同人群展开同一主题。", "04-script-and-planning/duizhaochao-script-generator/SKILL.md"),
    ("planning", "mrbeast-skill", "YouTube 叙事策划", "策划方法",
     "为标题、开场承诺和中段信息节奏制定检查清单。", "04-script-and-planning/mrbeast-skill/SKILL.md"),
    ("style", "andy-paper-collage-explainer", "纸质拼贴解说", "Canvas · JavaScript",
     "用纸张层叠、运动与遮挡来组织讲解画面。", "05-stylized-effects/andy-paper-collage-explainer/SKILL.md"),
]

CASES = [
    {
        "id": "manim",
        "title": "《AI 救赎》",
        "subtitle": "从公开画面到可复现的 Manim 动画",
        "evidence": "公开截帧",
        "summary": "仓库公开了《AI 救赎》的导演版和社交版截帧。另有一套独立的注意力机制动画示例，可从单个场景开始复现。",
        "proof": "仓库 README 将两张图标为作品的发布截帧。本页提供这两张图及示例源码，完整视频的公开播放页尚未核实。注意力机制示例与《AI 救赎》截帧分别有出处。",
        "image": "ai-redemption.png",
        "alt": "《AI 救赎》导演版公开截帧，低光下的雕像特写和中文字幕",
        "caption": "《AI 救赎》导演版截帧 · Andy-Video-Skill 仓库",
        "start": "已可运行的 Python 和 Manim 环境，以及仓库的注意力机制示例。将自己的题材换成一个能画出来的概念。",
        "steps": [
            ("先定图形关系", "写一句要讲懂的话。以注意力机制为例，先定 Query、Key、Value 的角色，给三者固定颜色。"),
            ("先渲染一个场景", "进入示例目录，用低清预览检查开场和文字停留时间。之后逐个检查四个场景。"),
            ("按目标画幅重新构图", "竖版在同一概念下重新放置标题、主体与字幕，避免直接把横版两侧裁掉。"),
        ],
        "command": 'cd 01-programmatic-animation/andy-manim-video/examples/attention_mechanism\nmanim -ql attention_mechanism.py AttentionIntro',
        "done": "导出前逐段回看术语、字距和字幕安全区。输出路径以 Manim 实际输出为准。",
        "sources": [
            ("作品截帧的仓库说明", "README.zh-CN.md#killer-feature--真实产出真实发布"),
            ("注意力机制示例与说明", MANIM + "examples/attention_mechanism/README.md"),
        ],
        "prompt": "manim",
        "tool": "andy-manim-video",
    },
    {
        "id": "p5-particles",
        "title": "宇宙级蒲公英",
        "subtitle": "p5.js 粒子动画",
        "evidence": "公开源码与画布截图",
        "summary": "以可预览的生成式粒子草图为例，拆出构图、运动和录制三个可单独校对的环节。",
        "proof": "证据是公开 HTML 草图和仓库的画布截图。示例运行时加载 p5.js 并需要支持 WebGL 的浏览器，截图用于展示画布状态。",
        "image": "cosmic-dandelion.png",
        "alt": "p5.js 公开画布截图，深蓝底上分布着白色与淡紫色粒子",
        "caption": "宇宙级蒲公英画布截图 · Andy-Video-Skill 仓库",
        "start": "从仓库取得 3D 示例 HTML，在支持 WebGL 的浏览器中打开。原版从 CDN 加载 p5.js。",
        "steps": [
            ("先看画面结构", "打开公开示例，观察粒子大小、深度和分布。先留出标题的负空间，再看运动是否分散注意力。"),
            ("一次只改一个参数", "先调粒子数，再调速度和辉光。对照相同尺寸的预览，记录哪些参数改善了画面。"),
            ("最后录制", "选择画布稳定并能表现主体的时间段，固定窗口大小。录制自有画面后，用目标设备检查帧率和边缘。"),
        ],
        "done": "保留 HTML、参数和一帧对照图。能打开草图、看到稳定画面、重新得到相同构图，即可完成该练习。",
        "sources": [
            ("3D 草图源码", P5 + "examples/cosmic-dandelion-3d.html"),
            ("p5.js Skill 文档", P5 + "skill.md"),
            ("公开画布截图", "showcase/assets/images/cosmic-dandelion.png"),
        ],
        "prompt": "particles",
        "tool": "andy-p5js",
    },
    {
        "id": "product-launch",
        "title": "15 秒产品演示",
        "subtitle": "真实界面、一次操作、看得见的结果",
        "evidence": "公开流程与示例简报",
        "summary": "Andy Video Director V0.4 把产品发布短片拆成可核对的三段证据，并输出分镜和交接说明。",
        "proof": "公开材料包括 V0.4 工作流、样例简报与 Python 检查器。产物是分镜和检查记录。取得授权画面并通过渲染器导出之后，才会有可播放视频。",
        "start": "准备产品版本、演示账号、一个真实操作、真实结果及公开使用许可。演示数据提前去标识。",
        "steps": [
            ("把一件事讲清楚", "只选一项功能，用一句话写明观众应该看懂什么。记下操作和预期可见结果。"),
            ("保留完整证据链", "录下进入同一产品界面、实际触发操作、结果出现。切换镜头时保留足以理解前因后果的时点。"),
            ("生成分镜和交接", "用 promo-init 生成计划，填好素材及旁白信息。用 promo-audit 检查并修完阻塞项，再用已安装的渲染器导出。"),
        ],
        "command": """DIRECTOR=00-orchestration/andy-video-director
python3 "$DIRECTOR/director.py" promo-init \\
  --brief "$DIRECTOR/examples/product-launch-brief.json" \\
  --out ./promo-preview

python3 "$DIRECTOR/director.py" promo-audit \\
  --plan ./promo-preview/product_promo_plan.json --assets-root .""",
        "done": "示例缺少真实素材时，审计可能阻塞。实际交付需从导出视频回看真实操作、结果、字幕、音画和使用许可。",
        "sources": [
            ("产品发布工作流", DIRECTOR + "PRODUCT-PROMO.md"),
            ("示例简报", DIRECTOR + "examples/product-launch-brief.json"),
            ("Python 导演 CLI", DIRECTOR + "director.py"),
        ],
        "prompt": "product",
        "tool": "andy-video-director",
    },
    {
        "id": "cinematic-workflow",
        "title": "电影感混合制片",
        "subtitle": "为匹配剪辑留下可审计的镜头记录",
        "evidence": "公开流程与审计源码",
        "summary": "Andy Video Director V0.5 用镜头级记录串联授权、视觉锚点、节奏和成本，适合有多种素材路径的品牌片或短蒙太奇。",
        "proof": "本站展示 V0.5 独立编写的流程和清单检查器。研究案例《China》由 zahT3 创作，来源和不同素材的许可见原仓库。本页的复现目标是通过自己的素材记录跑完审计。",
        "start": "准备原创主题、经许可的素材、目标画幅和帧率。做一份自己项目里的预览与镜头记录。",
        "steps": [
            ("定视觉锚点", "选一项能跨镜头接续的视觉元素，记录它在画面的测量位置。每个画幅单独构图。"),
            ("为每个镜头选制作方式", "比较可用授权实拍、代码动效、静帧和 3D。只有运动撑起叙事时，再评估生成视频的预算。"),
            ("用清单做检查", "按真实素材和证据填 JSON 后运行 cinematic-audit。回看片段与全片，复核音画、节奏和每段许可。"),
        ],
        "command": """DIRECTOR=00-orchestration/andy-video-director
python3 "$DIRECTOR/director.py" cinematic-audit \\
  --manifest "$DIRECTOR/examples/cinematic-manifest.json" \\
  --assets-root .""",
        "done": "公开示例有意保留缺失证据以演示拦截。实际验收记录输出文件、逐镜复核和完整人工回看。",
        "sources": [
            ("V0.5 工作流及上游许可", DIRECTOR + "CINEMATIC-WORKFLOW.md"),
            ("示例镜头清单", DIRECTOR + "examples/cinematic-manifest.json"),
            ("zahT3《China》公开研究仓库", "https://github.com/zahT3/china/tree/8051bd96e34cbc9b0f625d3605fd921e8055bba5"),
        ],
        "prompt": "cinematic",
        "tool": "andy-video-director",
    },
]

PROMPTS = [
    ("product", "产品演示分镜", "真实产品操作", "cases/product-launch/",
     """你负责规划一条 15 秒产品演示。输入为[产品版本]、[观众]、[真实操作]、[界面可见结果]、[可公开素材]和[目标画幅]。
先写出观众看完能复述的一句话。把全片拆成「进入界面、触发操作、核对结果」三段。为每段给出秒数、可见动作、旁白、素材文件和验收条件，三段总时长为 15 秒。
缺素材或缺声称的来源时列出补拍项。保留真实动作顺序；隐藏账户、通知和客户信息。先交分镜与素材表供审阅。"""),
    ("manim", "概念动画分镜", "Manim 教学", "cases/manim/",
     """把[概念]做成面向[受众]的一段 Manim 短讲解。只讲一个因果关系，用三幕写出疑问、解释和回扣。
为每幕列出要画的对象、它的位置与颜色、首尾状态、出现顺序、预期时长和旁白。相同概念全程用同一颜色。把公式先用口语解释，再决定是否需要出现在屏幕上。
最后提供首场低清预览命令，并列出读字时间、字号和安全区三个验收点。"""),
    ("particles", "粒子动效草图", "p5.js 浏览器动效", "cases/p5-particles/",
     """用 p5.js 为[题材]做一段可循环的粒子动效。先写出画面主体、固定机位、背景、负空间和循环边界，再实现。
把随机种子、粒子数、速度、颜色和辉光做成独立配置。先做低粒子预览，并提供确定性的静态帧以便检查构图。把入口、依赖、画幅、运行方法和浏览器需求写清楚。
验收时比较循环首尾，检查手机尺寸的标题区和帧率。使用自己的图形或已授权素材。"""),
    ("cinematic", "混合镜头清单", "电影感制片", "cases/cinematic-workflow/",
     """为[主题]写一份[时长]秒的混合制片镜头表，画幅为[画幅]、帧率为[帧率]。指定一个能跨镜头出现的视觉元素及其位置容差。
逐镜记录起止帧、叙事任务、制作方式、授权证据、验证用画面和备选方案。对相邻匹配剪辑标出上一镜的出口线和下一镜的入口线。把尚未测量的数据留待测量。
先安排可用素材和低成本预览。对可能收费的镜头列明计费单位、重试上限、最坏情况价格和需批准的项。确认素材与方案后再进入渲染。"""),
    ("screencast", "长录屏粗剪单", "录屏转短片", "guide/recording/",
     """我提供[带时间码的转写]和[关键帧时间]。为面向[观众]的[目标时长]录屏短片找一个最容易验证的结果。
标注三个候选片段的原始起止时间、用了什么步骤、结果出现在哪一帧、切掉前文后是否听得懂。推荐一段并写剪辑顺序、字幕文字、画幅调整和需要遮盖的区域。
输出时间码表并注明所有不确定项。保留真实操作因果。使用同一素材导出的版本须分别检查字幕与安全区。"""),
    ("react", "知识卡分镜与组件", "React 导出工作流", "tools/#react-video",
     """把[主题/讲稿]改写成[画幅]知识短片。给每张卡片分配一句话、可视化对象、出现时间和持有时间。优先用简单形状、排版和高对比度表达信息。
生成可运行的 React 组件；标注播放时间来源、字体、素材文件、输出尺寸和依赖。将动画绑定到可重放的时间轴，避免截图时依赖不确定的加载时点。
先输出一张静态样片和低清预览的检查步骤，再列出合成 MP4 的依赖与命令。"""),
    ("script", "口播脚本复审", "脚本与策划", "tools/#dbs-script-flow",
     """审一版面向[观众]的[目标时长]口播：[脚本]。按开头、提出问题、给出证据、下一步四处找信息断点。
每处指出原句、观众会缺什么信息、最少需要改哪句、配什么已有画面。对于夸张数字或绝对化承诺，标出来源是否清楚；没有来源就改成可证明的描述。
最后给出可朗读的修订稿和一张检查表，提醒我用实录语速核对时长。"""),
    ("export", "导出验收和交接", "发布前检查", "guide/#qa",
     """审查[视频文件]及[字幕、旁白、素材许可、分镜]。列出实读文件名、目标平台、实测尺寸、时长、帧率和音轨，并核对字幕、安全区、黑帧、声音同步与素材权限。
按「证据、影响、修复、复测」记录每一项。把无法读取或尚未检查的项写成待验收。保留一份可重复执行的校验命令、一条回看片段记录和最终文件名。"""),
]

GUIDES = [
    ("", "上手教程", "安装 Skill、跑一次导演路由、做首个镜头，再验收真实导出。",
     "从一个明确的目标出发。你可以先读源码、运行路由，再按需要装一个渲染环境。"),
    ("recording", "把录屏剪成一条能看懂的短片", "用时间码、真实操作和平台安全区交付一个录屏片段。",
     "从一条可公开录屏和一段带时间码的转写开始，先把一个结果讲完整。"),
]
