# 执行与检查

下文用 S 表示本技能目录的绝对路径，先设置 shell 变量 S。脚本只读取输入，review 写入新的空目录。需要 Python 3.9+，媒体处理要有 ffmpeg 和 ffprobe。运动函数用 ESM，复制到新工程并随项目交付。JSON 示例只演示格式。

```json
{"fps":30,"frames":120,"width":1080,"height":1920,"audio":true,"idea":"看水面就知道杯子刚停下",
"shots":[
{"start":0,"end":48,"visual":"侧面，杯底与木桌的缝隙收窄","focus":"杯底，画面中下","action":"下落，接触后轻震","sound":"瓷底触木","hits":[39],"exit":"沿杯口椭圆切俯视"},
{"start":48,"end":120,"visual":"俯视水纹抹平窗框的倒影","focus":"水面中心","action":"波纹衰减，窗格恢复","sound":"余振淡出","hits":[],"hold":[91,120],"exit":"定住倒影结束"}]}
```

帧号用全局整数，起点含、终点不含。hits 是需要检查的实际事件帧，可为空。hold 是主信息稳定可读区间。实际项目可扩展 asset、camera、anchor、layer 等字段。有声片默认沿用 [清华原混音与卡点](music.md)。明确换音乐再根据新乐句排拍。

```sh
python3 "$S/scripts/director.py" check plan.json
python3 "$S/scripts/director.py" review plan.json film.mp4 review-01
```

仅当用户明确要求分析新音乐或换曲时，运行 `python3 "$S/scripts/director.py" beats music.wav --fps 30 > candidates.json` 获取低频起音候选。它会漏掉高频拍和弱拍，也会把贝斯音当鼓点。对照波形与实际听感，只选对故事有用的拍。音乐剪过就重新测。review 检查帧数、尺寸、平均帧率、音轨存在与时长、完整解码，按顺序输出每页 20 格。默认等长版查看 original_v4_mix，若为 false 先查音轨再交付。只有 music 为 custom 时分析新音乐，此时 review.json 给出每格对应的帧号及最近低频起音相对目标帧的偏差，正数表示低频起音较晚。偏差只供排查，不能当作自动听审。检查音量、静音、黑尾、闪帧及字幕需另行看听。

详见 [跨镜连续性与实片检查](continuity.md) 的 cuts、motion、信号偏差与复查步骤。

做卡点片时在对应镜头声明 `impacts`，按[重拍动作与复查](impacts.md)记录主体数据，复核时追加 `--trace trace.json`。旧工程可沿用现有命令。

## 运动接线

- Remotion 用 useCurrentFrame 和 useVideoConfig，在 Sequence 内以 localFrame + start 还原全局帧。将 plan.shots 映射到 Sequence，durationInFrames=end-start。重叠的图层提前挂到父级。Canvas 将同一全局帧传给 draw，逐帧重置变换，等待媒体解码。字体打包，粒子用种子生成一次，按帧解析位置。禁止每帧随机导致抖动。
- track(f,[[帧,值],...]) 使用平滑分段，适合姿态与停顿。连续飞行勿在每拍归零速度，用基础漂移加多次距离 × accent(f,beat,fps)。zoom(a,b,p) 取几何插值，镜头围绕目标而非默认中心变焦。
- snap(f,beat,fps,过冲比例,速度倍数) 返回单次换档进度。节拍密时缩小过冲并增大速度倍数，绝不截断过冲至 1。卡片常用 .03–.055，轻小色块可试 .08，庄重标记可归零。先看绝对像素，移动 1000 px 时 5.5% 已是 55 px。
- land(f,beat,fps,力度) 的 lift 乘起始离地距离。cameraY 乘短边约 .003 作为相机偏移，shadowBlur 和 shadowOffset 按短边/720 缩放。硬物不得穿透桌面。labelScale 只给柔性标注。光影、主体、相机分层，不要一起弹。
- ctx.drawImage(img,...crop(img.width,img.height,w,h,u,v,z,tx,ty))。焦点和目标归一化，z≥1。标识用 contain，别裁边。跨镜目标遇到边界夹紧时验算实际坐标。
- drag(f,start,duration,fps,[x0,y0],[x1,y1]) 返回 tip、clip、approach、opacity。未到预备期隐藏指针，预备期用 approach 将指针从画外插到起点，再用 tip。clip 只遮元素，opacity 只管指针与选框。duration 是项目帧数。

## 返工判断

1. 按 1 倍速观看，第一眼落在哪里？找不到主角就压低背景亮度或去掉并行动作。遮住品牌仍辨不出卖点就重写证据镜。
2. 检查每次切换的前后帧。快闪锚点漂移就按实际字宽重排。转场跳变就将两镜坐标投到同一画布重新对齐。触地拖拍先移动峰值，再移动切点。
3. 最后看完整 MP4，确认手机上读得完、无字体回退、台词清楚、声音自然结束。打包时在新目录复跑关键帧，保证相对路径和启动命令可用。

## 无 Remotion 时直接编码

使用 Node 20+ 与带 libx264 的 FFmpeg。先 check，再执行下方命令。scene.mjs 由当前主题单独编写，导出异步函数 draw({frame,plan,shot,local})，返回完整画面连续的 RGBA 字节，如 Canvas 的 ctx.getImageData(0,0,plan.width,plan.height).data。每帧先画不透明底。输出目标须为新路径。默认有声版自动定位原混音，静音版设置 audio 为 false。两者都不传第四个参数。用户明确换曲时设置 music 为 custom，在命令末尾追加新音频路径，此时会按画面长度补静音或裁切，先手工处理乐句结尾。仅执行本项目已审阅的场景代码。

```sh
node "$S/scripts/render.mjs" plan.json scene.mjs film.mp4
```
