# 国风瑞兽娃娃废墟飞行（同 Prompt 换风格）

> 分类：动态表现力 ｜ 场景：多镜头快速运动场景·国风换风格 ｜ 模型：HappyWan

**效果点评**：与「怪兽宝宝废墟飞行」共用同一条 6 镜头 Prompt，仅将 4 张参考图 AI 改绘为国风神话朋克风格后重新生成：小怪兽→幼年貔貅/年兽（金色独角、朱砂眉纹、青铜鎏金机关背包，云雷纹+蓝色符文、莲花喷口），宝宝→年画娃娃（冲天鬏、眉心红痣、红刺绣肚兜），背景→崩塌的中式木构楼阁/战船废墟（朱红梁柱、斗拱飞檐、麻绳锁链，保留光柱与海景构图）。动作、运镜与节奏保持一致，验证了「换参考图不换 Prompt」的风格迁移工作流。happywan-prime 多图参考模式：1080P / 16:9 / 30s / 24fps，含音效无音乐。改绘参考图已去除生成水印。

## Prompt

```text
镜头1-极特写(Extreme Close-up)，镜头聚焦于小怪兽背后的金属喷气背包喷口，伴随机械启动的脆响，耀眼的蓝色尾焰骤然喷发，强烈的蓝光瞬间照亮小怪兽的毛发和小宝宝圆瞪的双眼。
镜头2-倾斜低角度仰拍/快速平移(Dutch Angle Low Tracking / Fast Pan)，强大的推力将地面的碎石和尘土猛烈掀向镜头，小怪兽紧紧护住胸前的小宝宝，两人化作一道蓝光拔地而起，斜向冲入巨大的废墟裂口。
镜头3-穿越机视角/高速穿梭(FPV Drone Shot / High-Speed Tracking)，镜头紧贴两人的背影，在坠毁的巨大战机残骸与垂落的钢筋间极速穿梭，惊险地擦过生锈的机翼，画面充满强烈的失重感与压迫感。
镜头4-主观视角/快速翻滚(POV / Barrel Roll)，从小宝宝的第一人称视角出发，画面跟随着小怪兽的规避动作进行360度快速翻滚，废墟顶部的神圣光柱与阴暗的岩壁在视线中剧烈交替闪烁。
镜头5-甩镜头/侧面特写(Whip Pan / Profile Close-up)，镜头猛地甩向侧方，捕捉到小怪兽咬紧牙关的紧张表情，它猛地侧身，带着咯咯大笑、手舞足蹈小宝宝手舞足蹈。
镜头6-垂直俯拍/极速俯冲(Vertical Top-Down / Dive)，镜头从悬崖高空垂直向下俯视，小怪兽拖着长长的蓝色尾焰直直坠向下方深邃的海洋，在即将触碰海面的瞬间极限拉升，强大的气流在海面上劈开一道巨大的白色浪痕，不要冲进海里。
说明：可以生成音效，不要生成音乐
```

## 输入素材（参考图）

> Prompt 中的 `@文件名` 对应下列参考图（仓库内为高清版，文件名可能带 `_高清` 后缀）；`图N` 按列表顺序编号。

- 图1：`国风参考图1-合体.png` — ![](../assets/monster-baby-guofeng-flight/input_images/国风参考图1-合体.png)
- 图2：`国风参考图2-瑞兽三视图.png` — ![](../assets/monster-baby-guofeng-flight/input_images/国风参考图2-瑞兽三视图.png)
- 图3：`国风参考图3-国风废墟场景.png` — ![](../assets/monster-baby-guofeng-flight/input_images/国风参考图3-国风废墟场景.png)
- 图4：`国风参考图4-娃娃三视图.png` — ![](../assets/monster-baby-guofeng-flight/input_images/国风参考图4-娃娃三视图.png)

## 输出视频

<video src="../assets/monster-baby-guofeng-flight/output_videos/国风瑞兽娃娃废墟飞行-30s.mp4" controls width="720"></video>

[国风瑞兽娃娃废墟飞行-30s.mp4](../assets/monster-baby-guofeng-flight/output_videos/国风瑞兽娃娃废墟飞行-30s.mp4)

---

来源：本地千问办公会话生成（happywan-prime，cn-beijing，任务 c2d5ef09-8986-4139-a15e-4561201e2df2）；原版案例见 monster-baby-ruins-flight。素材与视频版权归原权利人所有，本仓库仅作学习研究整理。
