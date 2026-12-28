# 旋移合拍 / Rotation × Translation  
## 原创抽象机械联动 Blender GT

本项目对应 ClawHunt #23782 所选方向：动态/物理模拟、机械联动、中等复杂度。本作品为纯虚构桌面几何教学展品，用动画解释圆周驱动点与直线随动点的相位关系。**坐标、尺寸与材质仅为Blender归一化艺术参数，不是实际机械制造、受力、安全、装配或工程设计建议。** 无武器、无现实设施/生产资料。第61帧半转时曲柄/连线共线，主视图会发生数学上的投影遮挡；这是抽象平面几何教学表示，不声称实际机械无干涉、碰撞验证或可制造性。

## 文件

- `SyncShift_GT.blend`：完整可编辑Blender原生参考工程。核心对象、控制空体、独立网格、材质、修改器、约束、驱动、动画均保留；打开无需运行外部Python或安装插件。
- `preview.mp4`：1280×720，30fps，原始帧1–120的4秒静音预览（真实逐帧渲染，H.264，不含音轨）。独立媒体复验实际完整解码120帧，0解码错误、0音频流；相邻119对逐帧样本均有变化。第121帧不进入预览。
- `keyframes/`：实际原生渲染帧1、31、61、91四张PNG，分别展示循环四相位；第121帧留在原生工程及验收记录用于端点一致性。
- `GT_TASK.md`：可反向拆出并独立验证的原生Blender任务说明和精确达标条件。
- `validate.py`：独立验收脚本，按原始冻结几何和约束核查所有121帧、反向相位的独立验证、原生结构及外部资源。
- `SOURCES.md`：实际逐文件来源、原创/AI辅助、许可边界；`source/`为本轮原始设计生成与渲染脚本，参考完整工程不依赖这些脚本运行。
- `evidence/`：真实执行的原生数学、结构、媒体、资源和画面复验证据；`MANIFEST_SHA256.json` 为本次交件逐成员摘要。

## 运行与编辑

实际环境 Blender 4.5.3 LTS，Windows11；Animation（原生关键帧）、Driver、Copy Location/Damped Track、控制Rig及Modifier存在；本题不依赖刚体/流体Simulation或Geometry Nodes，不称有该类仿真。使用原生普通工作区，文件打开时关掉自动运行Python脚本（命令行 `--disable-autoexec`）。无需其他插件、网络、素材下载、字体文件、账号或付费工具。灯光与摄影为原生Eevee，默认相机为三分之四主视图。

打开原生工程，时间范围1–121，30fps；直接播放，或拖动关键帧。控制集合 `GT_Rig_Controls` 的 `Phase` 空体自定义属性 `Phase` 以原生关键帧线性从0到2π；`O/A/B`标记、`ConnectingRod`、`CrankArm`、`SliderBlock`及销钉等独立对象保留可读名称与原生约束/驱动，视觉集合与核心分离。可以定位材质、Modifier和约束编辑；不应Apply或合并为最终网格后删除动态关系。工程不是由视频或图片替代。

先在**干净原始解包目录**运行 python -B verify_package.py . 核对完整清单成员及SHA-256，保留原包。Python3仅是完整性/媒体核验的标准库工具，不是Blender场景依赖。之后复制整个项目到新的可写测试目录，新增日志、渲染及改作只写测试副本。一旦测试副本增加文件，需重新核验原包时回原干净目录，不放宽清单。实际运行独立验收脚本（以 Blender 可执行文件真实本机路径替换命令中的 blender）：

```powershell
blender --disable-autoexec -b SyncShift_GT.blend --python-exit-code 1 -P validate.py -- --json evidence/validate-replay.json
```

可独立复验的原始几何式、示例帧、误差和失败条件见 GT_TASK.md 与真实验收记录。完整validate.py在内存反向、验证后恢复；受测Agent真正另存负相位文件时，使用独立实测的专用裁判（原始7/7、另存反向重开5/5）：

~~~powershell
blender --disable-autoexec -b learner-reverse.blend --python-exit-code 13 -P source/qa/independent_blend_acceptance.py -- --mode reverse --report evidence/learner-reverse.json
~~~
此脚本验证受测者负末相位与全部121帧，不以标准源码或绝对文件hash判答；实际 reverse 文件请用受测者独立完成并另存的副本路径替换。另可在可写测试副本用 python -B run_negative.py <Blender可执行路径> SyncShift_GT.blend negative-replay（新目录，Python3.11+），实测六故障均非0。若需要从原生工程重渲，在另一测试副本使用本机Blender按下列实际重放入口另生成证据：

~~~powershell
blender --disable-autoexec -b SyncShift_GT.blend --python-exit-code 1 -P source/integration/render_frames.py -- --out render-work/frames
blender --disable-autoexec -b --factory-startup --python-exit-code 1 -P source/integration/encode_preview.py -- --frames render-work/frames --out render-work/preview.mp4
python -B source/integration/verify_media.py --frames render-work/frames --mp4 render-work/preview0001-0120.mp4 --json render-work/media-check.json
blender --disable-autoexec -b --factory-startup --python-exit-code 1 -P source/integration/compare_endpoints.py -- --frames render-work/frames --json render-work/endpoint-check.json
~~~
输出动画文件实际由Blender附上帧范围；若显示文件名不同，应使用实际生成的MP4再检查。source/qa/independent_media_acceptance.py 是额外可选的独立全视频解码验证（实际使用本机已有FFmpeg、ffprobe及Pillow，命令行需提供 --mp4、--out、--ffmpeg、--images）；这些工具不随包分发、不是原生工程或基础标准库媒体验收依赖。所有新增文件仍只在可写测试副本。MP4仅为预览，不是参考答案的唯一内容。

原竞标内容反馈曾对资源完整性（criterion_1）、结构复杂度（criterion_3）及来源授权（criterion_5）要求补证；本次以实际原生文件、真实资源/结构/渲染与逐文件来源复验对应它们，证据见ACCEPTANCE_MATRIX。旧报价评分不代表本次成品已获官方认可。正式买方验收和资金结算另以真实官方结果为准。此说明不将开发或独立测试冒充实际客户认可。

## 本交付版的隐私清理和复验

最终包中的 .blend 是 Blender 原生另存的清理版：仅中性化临时文件浏览器目录状态，并覆盖该字段固定长度缓冲的遗留内容；核心对象、节点、几何、相机、灯光和动画不变。原工程实际渲染产生的四张关键帧在客户复制件去除非必要文本、EXIF及位置元数据，原压缩图像块和保留的必要显示信息不改，完整解码RGBA逐像素完全一致。预览MP4原字节不变。生产原始文件保留在制作方私有记录，不随包分发。

evidence/NATIVE_SCENE_EQUIVALENCE.json 为实际禁自动脚本重新打开原件/清理件的全对象121帧变换、5关键帧所有可转换网格几何、基础网格、曲线、节点材质、相机与灯光和渲染设置摘要等价验证（125对象、68基础网格、49曲线、15个重开后材质）。evidence/PNG_PRIVACY_PIXEL_PROOF.json 逐张列出旧/新文件与RGBA SHA；evidence/BINARY_MEDIA_PRIVACY_SCAN.json 为保留PNG块、MP4自身媒体引用及解压后Blender内容的实际隐私模式核验。生产渲染及端点记录为历史真实原始渲染；其旧文件哈希通过上述对应映射核对，不是本包清理后文件的校验依据。最终原生11/11、6个故障拒绝与独立买方模拟7/7及实际反向重开5/5均为清理后的同一文件SHA实际重跑；记录实际测试名 normalized-r2.blend 与包内 SyncShift_GT.blend 内容同一SHA。最终媒体解码针对同字节MP4和清理后的关键帧。对比脚本保留，原始含机器状态的素材不分发；整包实际核验以MANIFEST为准。再生成作品并分发时也须检查本机软件生成的非视觉元数据。
