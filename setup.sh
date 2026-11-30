#!/bin/zsh
# Prepara o ambiente do zero. Roda uma vez por máquina.
set -e
cd "$(dirname "$0")"

PY=${PY:-$(command -v python3.12 || echo "$HOME/.local/bin/python3.12")}
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

npm install --silent

# ffmpeg com libass, loudnorm e silencedetect
if [ ! -x bin/ffmpeg ]; then
  npm install --silent --no-save ffmpeg-static ffprobe-static
  mkdir -p bin
  cp node_modules/ffmpeg-static/ffmpeg bin/ffmpeg
  cp node_modules/ffprobe-static/bin/darwin/arm64/ffprobe bin/ffprobe
fi

# Modelos oficiais do MediaPipe (Google), usados para rosto e recorte da thumb
mkdir -p modelos
BASE=https://storage.googleapis.com/mediapipe-models
[ -f modelos/face_landmarker.task ] || curl -fsSL -o modelos/face_landmarker.task \
  "$BASE/face_landmarker/face_landmarker/float16/latest/face_landmarker.task"
[ -f modelos/selfie_multiclass.tflite ] || curl -fsSL -o modelos/selfie_multiclass.tflite \
  "$BASE/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite"

# Reconhecimento de rosto do OpenCV (separa convidado e apresentador na thumb)
Z=https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models
[ -f modelos/face_detection_yunet_2023mar.onnx ] || curl -fsSL -o modelos/face_detection_yunet_2023mar.onnx "$Z/face_detection_yunet/face_detection_yunet_2023mar.onnx"
[ -f modelos/face_recognition_sface_2021dec.onnx ] || curl -fsSL -o modelos/face_recognition_sface_2021dec.onnx "$Z/face_recognition_sface/face_recognition_sface_2021dec.onnx"

echo "pronto"
