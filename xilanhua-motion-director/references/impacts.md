# 重拍动作与复查

沿用已确定的时间表和音乐。先看同一重拍前后的画面。保留已踩准的镜头，优先修连续弱拍、提前减速、拖拍和收尾不稳。分镜数和时间点相同也可能呈现完全不同的力度。

## 先选落点

| 动作 | 重拍当帧 | 收住 |
| --- | --- | --- |
| 硬切 | 新画面已经出现，固定词位置不动。需同步的换字和换景共用帧号 | 核对相邻两帧。单列 cuts，无需虚构连续位移 |
| 快推、退镜、揭示 | 实际位置变化最大。30 fps 下先试前一帧 17%、当帧 72%、后一帧 92% 的单步进度 | 后 3 帧缓停，约束遮罩边界。末拍留出全景或标题 |
| 照片、书封落地 | 刚性主体第一次触及目标，间距归零 | 影子收紧，相机或纸签轻回弹，硬物不穿透 |
| 停顿或阅读 | 已到目标且稳定。分镜标注 hold | 保留读字时间。静帧无需制造运动峰值 |

连续推进先确定锚点，分拍增加实际位移或覆盖面积，用两拍之间的静止衬托下一拍。各步如果只是同样亮度的小块擦除，改为引出新主体或扩大景别。先试最大差异的一段。全片不要每拍都弹，不要叠加音效掩盖错位。

## 让渲染与测量共用函数

在 plan.json 每个相关镜头加 `"impacts":[30,45]`，只取该镜头 hits 里正整数、递增且唯一的明确推进或接触帧。不要把起步、停顿、纯切镜或全部 hits 填进去。建议覆盖开场、拉远、落地和高潮。以下是 30 fps、至少 52 帧的同一镜头示例。拷贝 scripts/motion.mjs 到工程。

```js
import {advance} from './motion.mjs'
import {writeFileSync} from 'node:fs'
const keys = [[30,180],[45,480]]
const widthAt = f => advance(f,0,keys,30) // 绘制遮罩也直接用 widthAt(f)
const traces = keys.map(([frame,to],i) => ({
  label:'遮罩宽度 px',kind:'accent',frame,from:i?keys[i-1][1]:0,to,
  start:frame-3,values:Array.from({length:10},(_,j)=>widthAt(frame-3+j))
}))
writeFileSync('trace.json', JSON.stringify(traces))
```

单步用 punch(f,beat,fps,rebound)，多步用 advance(f,初值,逐拍绝对目标,fps,rebound)。rebound 默认 0。柔性层可试 0.02 到 0.05。先核算实际像素，6 帧内回稳。已有 snap 适合换档起步，需峰值踩拍时用 punch。硬物用 land，将 lift 乘离地距离取样，kind 写 contact，from 写初始距离，to 写 0。拍间太短先缩短回弹，切勿把连续轨迹硬重置。

每个选定拍点记录一个有方向的标量，from 和 to 是该步目标范围。values 从全局 start 起逐帧连续，覆盖起势到落稳，包含重拍前后，避免下一动作混入。使用实际渲染的坐标、裁切后的边界或对数缩放，标明单位。不能抄理想曲线作为测量值。检查主体与图层是否真的可见。

## 核对编码结果

```sh
python3 "$S/scripts/director.py" check plan.json
python3 "$S/scripts/director.py" review plan.json film.mp4 review-01 --trace trace.json
```

查看 review.json 中的 impacts 和对应抽帧。用同一组 targets 对比修改前后。没有源代码时省略 --trace，明确未测主体位移。

- visual_recheck 标出没有可辨峰值或峰值偏离超过约 1 帧的拍点（30 fps）。帧差受背景切换、闪光和遮挡影响。视觉峰值正常也要看主体。
- samples 的 progress 是当帧进度，beat_step 和 travel 保留输入单位，peak_delta 正值代表晚到。overshoot 是超过目标的最大比例，settled_frame 是从此到取样结束都在目标 1% 以内的首帧，hold_samples 仅计该窗口。用多帧看回稳，另查读字时长。
- trace_recheck 指向需复看的样本。30 fps 的急推提示条件包括进度低于 50% 或高于 96%、单帧推进小于 30%、过冲超过 8% 或超过 0.2 秒仍未收住。接触独立检查首次到达和穿透。阈值用于定位，保留有意设计的偏移并说明理由。
- 先查方向、幅度与帧号，再查最终合成是否被遮住。按正常速度带声复看，分别说明程序结果、抽帧观察与未完成的听审。
