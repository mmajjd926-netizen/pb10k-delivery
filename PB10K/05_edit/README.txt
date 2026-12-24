没有使用 AE / PR / 达芬奇。
1) blender -b 01_project/PB10K.blend -P 05_edit/compose.py -- 04_render png
2) ffmpeg -framerate 24 -i png/frame_%04d.png -c:v libx264 -crf 15 -pix_fmt yuv420p 07_output/PB10K_final.mp4
