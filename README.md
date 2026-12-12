# Xilanhua Motion Director · 西兰花动态视觉导演

给 Codex 一个主题，让它把想法拆成镜头，写出动画代码，再检查导出的 MP4。

比如要拍一副墨镜，镜头可以从金色铰链切入，沿镜腿推到字标。字标留在原位，背后的版面连续闪切。最后一张版面缩成样片墙里的一格，样片再缩成点，连成镜框的轮廓。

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

**一句话做横屏宣传片**

```text
$xilanhua-motion-director 给北京语言大学做一支横屏宣传片。从一句“你好”开始，让不同语言的文字接成校园路线。用我提供的素材和可用的配乐，交付有声 MP4 和可编辑工程。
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

## 运行示例

只写分镜可以直接对话。实际出片需要能读写文件、执行代码和调用媒体工具的环境。下面的示例使用 **Python 3.9+、Node.js 20+、FFmpeg 和 ffprobe**，FFmpeg 需支持 libx264 和 AAC。无需额外的 npm 包、字体、图片或音乐。Remotion 项目另需相应项目依赖。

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
| 编排动作、生成点音、接入 Remotion 或 Canvas | [时间轴](xilanhua-motion-director/references/timing.md) · [逐帧制作](xilanhua-motion-director/references/production.md) |
| 检查分辨率、帧数、音轨、异常画面突变和低频起音 | [成片复核](xilanhua-motion-director/references/continuity.md) |
| 对比同帧率、同时长、同画幅比例的参考片与新片 | [左右对照工具](xilanhua-motion-director/scripts/reference.py) |

Skill 为 Codex 提供导演方法、运动函数和检查脚本。每个新题材的场景代码仍需按实际内容编写。亮度变化峰值可能来自闪光，低频起音也可能来自贝斯。两者只能提示哪些帧值得复看，画面和听感仍需人工判断。

## 参考与素材

剪辑方法参考 [HaoYuanxinn 的清华大学宣传片工程](https://github.com/HaoYuanxinn/tsinghua-promo-prompts)，[源码观察笔记](xilanhua-motion-director/references/source.md) 记录了可迁移的动作细节。本仓库不附带原片、混音或品牌素材。公开发布作品前，请核实所用图片、音乐、字体与标识的使用权限。
