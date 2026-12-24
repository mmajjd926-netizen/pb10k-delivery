# PB10K 充电宝爆炸图动画：正式交付（订单 5572，BB-0418/2730）

成片 24.0 秒，576 帧，24 fps，1920×1080，4 个镜头。工程为 Blender 4.5.18 LTS，单个 .blend。

- 成片：`PB10K/07_output/PB10K_final.mp4`
- 工程：`PB10K/01_project/PB10K.blend`
- 逐帧图（EXR 16 位半精度，每镜一个子目录）：`PB10K/04_render/`
- 看片说明、权利说明、分镜表、工程清单：`PB10K/REVIEW_看片说明.md`、`PB10K/RIGHTS_权利说明.md`、`PB10K/shotlist.csv`、`PB10K/manifest.json`

整包下载（一个 zip）：见本仓库 Releases 里的 `PB10K_delivery.zip`。

## 核对方法

```
blender -b PB10K/01_project/PB10K.blend -P PB10K/01_project/inspect_blend.py      # 镜头、相机关键帧、材质、外部文件、未烘焙仿真
blender -b PB10K/01_project/PB10K.blend -P PB10K/01_project/check_collisions.py   # 零件穿插检测
ffprobe PB10K/07_output/PB10K_final.mp4                                          # 分辨率、帧率、时长
```
