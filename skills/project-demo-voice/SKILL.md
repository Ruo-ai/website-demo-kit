---
name: project-demo-voice
description: 为网页 PPT 的总览、局部讲解和小喇叭，以及真实网站演示视频制作中文旁白。用于编写讲稿、复用晓晓 Dragon HD Flash 音色、按实测语音对齐镜头与字幕，或在案例数据更新后重配受影响的讲解。
---

# 项目演示中文配音

先确认交付的是网页演示页面音轨、实录视频旁白，还是两者。它们共用音色，讲稿和时间线各自维护。下面的路径和命令相对原项目 `Public-Opinion-Analysis` 根目录。移植时先找目标项目里的页面清单、可点击控件和录屏分镜，再对应替换。

## 写到观众正在看的地方

1. 按真实页面次序列出每一步画面、操作、可核对的结果、下一步去向。为步骤保留稳定的 ID，修改讲稿时按 ID 回到镜头。
2. 网页演示的开场用「赛事搭子」身份简要介绍网站，跟着首页构建、登录、进入工作台的动画，在最后一句引出功能介绍。板块小喇叭可以单独播放，第一句就说清当前讲什么。整页自动播放时，各段相接也要自然。
3. 案例视频面向课堂，沿用「老师、同学们，大家好！我是本组的汇报人」的开场。接下来说本组分享的系统及用途。每段顺着操作讲清“看哪里、为什么点、看到了什么”。结尾用上一步的结果引出下一步，例如“知道情绪分布后，再看看观众具体在争论什么”。
4. 有数据的板块挑一处讲透。话题可讲第一组的实际内容，其余组概括带过。读数字要交代任务、单位和统计范围，评测结果说清对照范围和样本来源；测试场次按真实来源描述。口播中把难读编号写成中文读法，画面保留原标签。对着截图、页面或本地统计核对后再合成。

## 使用同一音色并复用缓存

| 项目 | 原版取值 |
| --- | --- |
| 音色 | 晓晓 Dragon HD Flash Latest，`zh-CN-Xiaoxiao:DragonHDFlashLatestNeural` |
| 合成入口 | `GET https://tts.smallyoung.cn/v1/audio/speech`，由原脚本传入 `text`、`voice`、`format` |
| 原始格式 | `riff-24khz-16bit-mono-pcm`，24 kHz、16 位、单声道 WAV |
| 朗读设置 | 保留该音色的默认演绎，原请求未指定风格或语速 |
| 复用条件 | 将 `音色ID + "|" + 完整讲稿` 的 UTF-8 字节做 SHA-256，命中且 WAV 有效就复用 |

交给外部配音服务的内容限定为已获准的讲稿。本项目包含可公开的汇总数字和整理后的案例结论；评论原文、逐条标注、帐号和凭据留在本地。先用相同音色缓存，服务暂时失败时沿用脚本的有限重试，失败应保留可用成品并说明缺失段。不要静默替换音色。

## 网页 PPT 的开场、整页和板块小喇叭

1. 开场是独立 WAV `frontend/public/media/project-tour/opening-xiaoxiao-dragon-hd-flash.wav`。对照 `frontend/src/project-tour.js` 的 `openingScenes` 和 `openingDuration`，让最后一句落在界面构建结束处。需要重配时沿用同一 `synthesize(text, cache)`，试听及核对实际 WAV 时长后再替换该文件。常规整页生成器从第一个功能页开始，开场文件需要单独处理。
2. 编辑 `frontend/src/project-tour-voice.js`。总览改 `stageVoice[页名]`，细节改 `detailLines[板块ID][镜头下标]`。例如，人工与自动判断对比图的第一段在 `detailLines['annotation-chart'][0]`，播放器通过 `detailVoice(panel, index)` 读取。新增、删除或重排步骤时，同步核对 `frontend/src/project-tour.js` 中的 `scheduleTourPage`、板块 ID、镜头标签及数量。
3. 从原项目根目录运行。需要可用的 Python、`requests`、Node 和包含 `libmp3lame` 的 FFmpeg。脚本支持 `--ffmpeg`、`--cache`，也可以通过 `FFMPEG_BINARY` 指定编码器。

   ```powershell
   python frontend/scripts/build_tour_voice.py
   ```

4. 原脚本按全站讲稿去重，每批最多并发两句，即使只改一句也会重排并编码全部页面。先指向原 WAV 缓存，只有缓存缺失的句子才会向配音服务请求。若仅获准重配一个板块且其他板块缺缓存，先补回本地缓存或只合成本次获准的句子。脚本以 `ceil(PCM 字节数 / 48)` 得到毫秒时长，重新排镜后在静音音轨的对应位置写入语音，遇重叠或越界时停止。所有页面编码成功后，写入 `frontend/public/media/project-tour/narration/<页面>.mp3`（单声道 64 kb/s）及 `frontend/src/project-tour-voice-lengths.js`。音频和时长表要一起交付。
5. 在 `frontend/src/views/ProjectTourView.vue` 的实际页面试听自动介绍、暂停、跨页和小喇叭。一个功能页共用一条 MP3；点击小喇叭应定位到选中板块的语音区间并按该板块结束。抽听一个页首、一个中间板块和最后一个板块，确认画面、字幕、讲解落在同一步。

技能附有[原版网页配音生成器](assets/build_tour_voice.py)，与制作项目中的脚本逐字节相同。在原项目优先运行项目内那份。移植时将模板放在新项目的 `frontend/scripts/`，配齐上文的排程和讲稿模块，再从项目根目录运行命令。脚本会从自身位置寻找同一份前端源码。

## 实录视频的旁白、字幕和章节

1. 读取 `.tools/tour-film/v2/voice/manifest.json` 与 `.tools/tour-film/cases/case_lines.tsv`。TSV 每行是 `镜头ID<TAB>讲稿`，只覆盖更新段落。`.tools/tour-film/cases/film.py` 将其与上一版合并，并在多任务对比加入四个研究维度。原案例成片共 64 段；其他项目按实际分镜确定段数。
2. 在保留原制作工作区的机器运行以下命令。`synth` 按 TSV 列出的覆盖行调用 `v2/voice/record.py`，最多并发三句，命中缓存就直接复用。上述对比图的第一段在视频中对应 `annotations/annotation-chart:0`。`master` 调用 `v2/voice/assemble.py` 重排全片。迁移还需原制作工作区的 `.tools/tour-film/voice/manifest.json`、`v2/voice/lines.tsv` 及 `v2/voice/raw/` 原声缓存。定位本机 FFmpeg，检查 `assemble.py` 中的 `FF` 及相关脚本的本机路径，并采用可导入 `audioop` 的 Python（如 3.10）。

   ```powershell
   python .tools/tour-film/cases/film.py synth
   python .tools/tour-film/cases/film.py master
   ```

3. 保留轻声字头，裁去合成器首尾多余的静音，段内短停，换页留换气。24 kHz 音频按 30 fps 对齐，每视频帧 800 个采样。原案例目标时长 595 秒，脚本验收范围为 480 至 600 秒；确有需要时才用轻微变速，触及脚本上限应缩短讲稿重录。
4. 交付 `.tools/tour-film/cases/voice/` 中的 `narration.wav`（整片旁白）、`manifest.json`（镜头及开口、收声时刻）、`narration.srt`（字幕）、`chapters.ffmeta`（章节）。字幕按中文标点分句，并吸附至音频的实际停顿。实录剪辑使用同一清单安排指针、点击、箭头、缩放。重配改变时长后，按新版清单重渲染受影响镜头并封装成片。

## 交付前试听

- 核对选定音色、首尾字、音量和相邻段落的衔接。连续听开场到登录、至少一次跨板块切换和最后一句。
- 网页开场结束时正好进入介绍；每个要交付的功能页有音频和时长项。单独点小喇叭与自动播放时都能听到对应内容。
- 视频核对 `start/end`、`speechStart/speechEnd` 与字幕时间单调、无交叉。抽看一次点击、一个具体数据和一次跨页，确保观众听到结论时能看到对应证据。
