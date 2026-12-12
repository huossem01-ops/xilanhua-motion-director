# 实现与检查

## 音乐和帧表

默认沿用 [清华原声和时间表](music.md)，不分析新音乐。仅当用户明确要求更换或分析新音乐时，先听段落、重拍、弱拍与停顿。固定速度时第 n 拍的秒数为第一拍秒数加 n × 60 / BPM，n 从零开始。弱起、变拍、现场录音以实际波形为准。让重音触发结果或最大位移，弱拍延续运动。阅读、口播和关键细节要留时间。

秒制输入需包含全片主张 idea、有声标记 audio、各镜构图 visual 与交接方式 exit。编译输出 sheet.json 可直接作为 [逐帧流程](production.md) 的 plan.json，用于 check、render 和 review。原始秒制文件只交给 timeline.py。复制 [磨豆机示例](grinder.json) 到项目改写。从技能根目录运行，Python 3 标准库即可。为输出选择新路径。

```sh
out=$(mktemp -d)
python3 scripts/timeline.py references/grinder.json > "$out/sheet.json"
```

- fps 为 1–240 的整数，尺寸为正偶数。已有分数帧率工程保持原设置，直接按工程帧率计算，跳过整数工具。
- shots 按时间排。id 唯一，anchor 写交接锚点，end 是绝对结束秒数。首镜从零开始，其余接上镜，右边界归下一镜。
- events 按时间排。time 是全片绝对秒数，action 写具体动作。同帧动作合写一条，静止镜头可用空数组。脚本将绝对时间四舍五入到帧后再求帧差。frame 给全片用，localFrame 给镜头内部用。
- sound 可省略或选 chime、thump、brush、none。--wav 生成 48 kHz 单声道合成点音，已有文件拒绝覆盖。点音可跨镜衰减。只有明确要求点音或独立工具测试时，才在输入文件中设置 "music": "custom" 并传 --wav。默认省略 --wav，省略 music 或指定 thu-v4 时禁止生成替代点音。

## 共用动作函数

将 [motion.mjs](../assets/motion.mjs) 复制进工程源码目录。函数输入为帧号。保持同一调用中所有时间的坐标系一致。原生 Canvas 与 Remotion 都能用。

```js
import {cuts, indexAt, accent, conveyor, drag, pullback} from './motion.mjs';

// f 是当前镜头的局部帧。以下为独立用法，按场景选用。
const card = indexAt(f, cuts(0, 48, 8)); // 区间外为 -1，非等距时直接传边界数组
const progress = accent(f, beat, fps); // 从重拍前约 0.1 秒起动
const offset = -cardWidth * conveyor(f, beats, fps); // 每拍一格，默认过冲 5.5%
const scale = pullback(f, [[0,0],[8,.36],[15,.37],[24,1]], 1, .18);
const {clip, tip, opacity} = drag(f, {box:[40,90,600,220],at:10,duration:7,corner:2,fps});
```

- keys(f, points) 对递增的帧值对做平滑插值。pullback 用它控制对数缩放进程，相邻值接近时形成短停。实拍变速需累加每帧速度得到源时间，避免直接拿帧号乘当前速度造成跳帧。
- drag 返回 [x,y,w,h] 裁切框、指针位置和指针透明度。corner 从 0 到 3 依次为左上、右上、左下、右下。先裁切绘制内容，恢复画布后再画选框与光标。opacity 只控制指针和选框，内容保持可见。
- 用 Remotion 时，Composition 读 sheet 的宽高、fps 和 durationInFrames。每个 Sequence 从 shot.start 开始，长 shot.durationInFrames，内部 useCurrentFrame() 配 localFrame。音轨独立放在根层。直接用 Canvas 时，按 start ≤ f < start + durationInFrames 选镜，局部帧为 f - start。跨切点的动作放在外层，或共享边界状态。

## 验证

```sh
node scripts/test_motion.mjs
python3 scripts/check_video.py "$out/sheet.json" /path/to/film.mp4 --audio
```

动作测试使用 Node 18+。文件检查需要 ffprobe，音频另需 ffmpeg。面向有时长元数据的恒定帧率 MP4。检查首条视频流尺寸、平均帧率、解码帧数和时长。--audio 另查首条音轨起点、时长和单声道混音是否全零。静音片省略该参数。不能据此判断听感、重音、构图或台词准确性。
