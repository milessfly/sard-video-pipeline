# GPU Setup — تفعيل الخلفيات الثقيلة

الأنابيب تعمل كاملة محلياً بلا GPU. لتفعيل طبقة الانتشار والأدوات:

## 1) ComfyUI (2D story بالانتشار + ثبات الشخصية)

### الخادم (جهاز GPU)
```bash
git clone https://github.com/comfyanonymous/ComfyUI && cd ComfyUI
pip install -r requirements.txt
cd custom_nodes
git clone https://github.com/Kosinkadink/ComfyUI-AnimateDiff-Evolved
git clone https://github.com/city96/ComfyUI_IPAdapter_plus
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite
pip install -r ComfyUI-AnimateDiff-Evolved/requirements.txt \
             ComfyUI_IPAdapter_plus/requirements.txt \
             ComfyUI-VideoHelperSuite/requirements.txt
# models:
#   checkpoints/v1-5-pruned-emaonly.safetensors
#   animatediff_models/mm_sd_v15_v2.ckpt
#   ipadapter/ip-adapter_sd15.safetensors
#   clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors
#   input/character_ref.png   ← صورة مرجعية للشخصية
python main.py --listen 0.0.0.0 --port 8188
```

### جهاز الأنابيب
```bash
export COMFYUI_URL=http://<gpu-host>:8188
python cli.py doctor        # comfyui_host: true
python cli.py run script.json --backend auto
```
CogVideoX / Wan2.1: نفس آلية الحقن عبر أي workflow API-Format مخصص
(`SARD_COMFY_WORKFLOW=/path/wf.json`).

## 2) Blender
```bash
sudo apt install blender
export BLENDER_BIN=$(which blender)
python cli.py run script.json --backend blender
```

## 3) Manim
```bash
pip install manim           # + libcairo2 libpango1.0-0
python cli.py run script.json --backend manim
```

## 4) Kokoro-82M (TTS محلي)
```bash
pip install kokoro soundfile && sudo apt install espeak-ng
# meta.narration_engine = "kokoro"
```

## 5) WhisperX (توقيت صوت خارجي)
```bash
pip install whisperx torch
```
```python
from pipeline.stage3_audio_captions.whisper_captions import align_whisperx
words = align_whisperx("voiceover.mp3", transcript, language="ar")
```

## الأداء المتوقع
| التكوين | زمن مشهد 4s |
|---|---|
| 2CPU (procedural) | ~15s |
| GPU + ComfyUI/AnimateDiff | ~60-180s |
| blender EEVEE | ~60-120s |
