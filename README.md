# Xilanhua Motion Director · 西兰花动态视觉导演

给 Codex 一个主题，让它把想法拆成镜头，写出动画代码，再检查导出的 MP4。

**试一句**　`$xilanhua-motion-director 给字节跳动做一支庄重的横屏宣传片，从北京的创业起点讲到全球业务。`

镜头可以从一间办公室展开，跟着创作者完成一次剪辑，再切到支撑服务的机房。时间轴上的最后一张照片占满屏幕，镜头继续拉远，城市灯光连成全球夜景。

默认采用清华大学 v4 的横屏节奏。**原声需要本地提供**，详见[音乐配置](#默认音乐与画面检查)。想先跑通流程，可直接试下方的独立示例。

![唱片标签跟着节奏弹入，镜头三次拉远展开成唱片墙，再推回第一张唱片](examples/pulse.gif)

*4 秒代码示例 · 三次拉远共用同一张中心唱片。GIF 为静音预览，[运行示例](#运行示例) 可生成有声 MP4。*

## 安装到 Codex

把下面这句发给有 GitHub 访问权限的 Codex。

```text
请用 $skill-installer 安装 https://github.com/huossem01-ops/xilanhua-motion-director/tree/main/xilanhua-motion-director
```

安装后，在下一条消息里输入 `$xilanhua-motion-director` 加上你的要求。如果没有识别，重新打开会话。仓库与技能子目录同名，安装链接最后的 `/xilanhua-motion-director` 要保留。

<details>
<summary>手动安装到个人技能目录（macOS / Linux）</summary>

在终端运行下面的命令。已有同名目录时会停止，避免覆盖本地修改。

```bash
(
  set -eu
  tmp=$(mktemp -d)
  git clone --depth 1 https://github.com/huossem01-ops/xilanhua-motion-director.git "$tmp/repo"
  dest="${CODEX_HOME:-$HOME/.codex}/skills/xilanhua-motion-director"
  mkdir -p "$(dirname "$dest")"
  mkdir "$dest"
  cp -R "$tmp/repo/xilanhua-motion-director/." "$dest/"
  test -f "$dest/SKILL.md" && echo "Installed: $dest"
)
```

也可以下载 [仓库 ZIP](https://github.com/huossem01-ops/xilanhua-motion-director/archive/refs/heads/main.zip)，解压后将含有 SKILL.md 的整个 xilanhua-motion-director 文件夹放入个人技能目录。保留 agents、assets、references 和 scripts。

</details>

## 怎么调用

| 你想做什么 | 可以直接这样说 |
| --- | --- |
| 拍出大型机构的规模 | 从具体的人和工作开始，镜头逐步拉远。整体庄重，保留快闪，中文标题别加粗描边。 |
| 修正糊字和单调 | 对比原尺寸和手机小图，检查标题最挤的瞬间。保留音乐，把重复的产品页换成操作和结果。 |
| 卡点不够爽 | 保留原混音。把照片墙拉远和连续推进的最大位移放在重拍上，用同一组帧对照修改前后。 |
| 按指定新歌卡点 | 换成我上传的音乐，分析重拍和停顿，再重排镜头。 |
| 暂时没有原混音 | 先出静音预览，保留原帧表。 |

**一句话做横屏宣传片**

```text
$xilanhua-motion-director 给北京语言大学做一支横屏宣传片。从一句“你好”开始，让不同语言的文字接成校园路线。用我提供的素材和清华原混音，交付有声 MP4 和可编辑工程。
```

**指定参考片，只看分镜**

```text
$xilanhua-motion-director 参考我上传的样片，为一台磨豆机写分镜。保留原片的画幅和节奏，逐镜说明观众在看哪里、哪个动作踩拍、下一镜怎么接。先不渲染。
```

**自由创作，改成竖屏**

```text
$xilanhua-motion-director 自由创作一支 9:16、12 秒的夜跑鞋广告。让鞋带两次穿过同一道光，第二次才看清反光纹路。交付 1080×1920 MP4。
```

**诊断已有视频**

```text
$xilanhua-motion-director 检查附件里第 8 到 12 秒的转场。逐帧找出文字跳动和动作拖拍的位置，给出帧号、可能原因和最小修改方案。保留其他镜头。
```

默认沿用清华大学宣传片第四版的横屏剪辑结构，1920×1080、30 fps、17 段，共 1165 帧，约 38.83 秒。指定其他参考、时长或比例时，以你的要求为准。说“自由创作”即可跳出这套结构。

## 默认音乐与画面检查

有声片默认沿用清华 v4 原片混音和卡点。只改主题、画幅或快闪风格时保持原声。明确要求换曲或分析新歌时才分析新音乐。原声包含音效，仓库不分发混音。把你可使用的原片放入工作项目的 `reference/thu-v4.mp4`，或把无损抽取的音轨放在 `reference/thu-v4.m4a`。也可设置 `THU_V4_MIX` 指向原文件。缺音源时先做画面并说明情况。详见 [音乐接入](xilanhua-motion-director/references/music.md)。

在视频项目根目录预检原声。下面的 S 指向已安装的技能目录，直接使用源码时改成仓库内同名子目录的绝对路径。

```bash
S="${CODEX_HOME:-$HOME/.codex}/skills/xilanhua-motion-director"
python3 "$S/scripts/soundtrack.py" locate
```

制作前先看六张关键画面。导出后按 [画面任务](xilanhua-motion-director/references/visual.md) 检查十六闪、操作前后、时间轴与高潮。默认帧表的成片可以用以下命令生成长边 360 像素的小图，打开输出目录下的 PNG，检查复杂汉字与亮背景重叠的瞬间。其他时长或画幅请先[调整取样帧表](xilanhua-motion-director/references/match.md)。

```bash
python3 "$S/scripts/visual.py" "$S/references/thu.json" film.mp4 review-small --long-edge 360
```

### 怎么查动作有没有踩实重拍

先标出需要有冲击力的几拍。快切看切帧，落地看接触，推进看哪一帧移动得最远。比如每半秒展开一段画面，前 3 帧起势，重拍当帧走完该步的约 72%，再收住。让后几步走得更远，把全景留给最后一拍。这个比例只用于一类急推镜头。

[重拍检查](xilanhua-motion-director/references/impacts.md)演示怎样从绘制函数取样，并对比主体位置和成片帧差。旧工程仍能直接运行。没有主体轨迹时只能筛查画面变化，无法据此确认物体速度。

## 运行示例

只写分镜可以直接对话。实际出片需要能读写文件、执行代码和调用媒体工具的环境。下面的示例使用 **Python 3.9+、Node.js 20+、FFmpeg 和 ffprobe**，FFmpeg 需支持 libx264 和 AAC。示例单独生成测试点音，无需额外的 npm 包、字体、图片或音乐。Remotion 项目另需相应项目依赖。

在 macOS 或 Linux 上运行以下命令。只安装技能子目录时不会附带仓库根目录的 examples。

```bash
git clone --depth 1 https://github.com/huossem01-ops/xilanhua-motion-director.git
cd xilanhua-motion-director
bash examples/demo.sh
```

终端最后一行给出 `pulse.mp4` 的位置。打开同一临时目录里的 `review` 可以查看抽帧图和检查报告。想改节奏就编辑 [时间表](examples/pulse.json)，想改镜头或颜色就编辑 [场景代码](examples/pulse.mjs)。每次运行都会生成新的输出目录。

## 它能检查什么

| 工作 | 对应文件 |
| --- | --- |
| 提炼参考片的切点、视觉锚点与镜头交接 | [参考迁移](xilanhua-motion-director/references/match.md) · [默认帧表](xilanhua-motion-director/references/thu.json) |
| 编排动作、接入原混音、用 Remotion 或 Canvas 渲染 | [时间轴](xilanhua-motion-director/references/timing.md) · [逐帧制作](xilanhua-motion-director/references/production.md) |
| 检查分辨率、帧数、音轨、异常画面突变和低频起音 | [成片复核](xilanhua-motion-director/references/continuity.md) |
| 对比同帧率、同时长、同画幅比例的参考片与新片 | [左右对照工具](xilanhua-motion-director/scripts/reference.py) |

Skill 为 Codex 提供导演方法、运动函数和检查脚本。每个新题材的场景代码仍需按实际内容编写。亮度变化峰值可能来自闪光，低频起音也可能来自贝斯。两者只能提示哪些帧值得复看，画面和听感仍需人工判断。

## 参考与素材

剪辑方法参考 [HaoYuanxinn 的清华大学宣传片工程](https://github.com/HaoYuanxinn/tsinghua-promo-prompts)，[源码观察笔记](xilanhua-motion-director/references/source.md) 记录了可迁移的动作细节。本仓库不附带原片、混音或品牌素材。公开发布作品前，请核实所用图片、音乐、字体与标识的使用权限。
