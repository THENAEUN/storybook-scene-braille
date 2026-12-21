import os
import sys
import json
from pathlib import Path
import torch
from PIL import Image
from tqdm import tqdm
from transformers import BlipProcessor, BlipForConditionalGeneration
from deep_translator import GoogleTranslator

# 저장소 루트를 import 경로에 추가하여 common 패키지를 사용합니다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.config import (
    BLIP_CAPTION_KEY, TRAIN_IMAGES_FOLDER, VAL_IMAGES_FOLDER, Y_TRAIN_NEW_FOLDER, Y_VAL_NEW_FOLDER,
)

# --- 1. 설정 ---
# [수정 필요] 경로는 common/config.py에서 수정
# 학습 이미지(X_train) → y_train_new, 검증 이미지(X_val) → y_val_new
IMAGE_FOLDER = TRAIN_IMAGES_FOLDER
OUTPUT_FOLDER = Y_TRAIN_NEW_FOLDER
VAL_IMAGE_FOLDER = VAL_IMAGES_FOLDER
VAL_OUTPUT_FOLDER = Y_VAL_NEW_FOLDER

# --- 2. 모델 준비 (BLIP Large: 성능과 속도의 균형) ---
print("BLIP Large 모델을 로드하는 중... (다운로드 금방 끝납니다!)")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Base보다 똑똑한 Large 버전 사용
MODEL_ID = "Salesforce/blip-image-captioning-large"
processor = BlipProcessor.from_pretrained(MODEL_ID)
model = BlipForConditionalGeneration.from_pretrained(MODEL_ID).to(device)

# 번역기 설정
translator = GoogleTranslator(source='auto', target='ko')

# --- 3. 실행 로직 ---
def generate_new_labels(image_folder=IMAGE_FOLDER, output_folder=OUTPUT_FOLDER):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    image_files = [f for f in os.listdir(image_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    print(f"총 {len(image_files)}개의 이미지를 처리합니다.")

    for image_file in tqdm(image_files):
        json_filename = os.path.splitext(image_file)[0] + ".json"
        output_path = os.path.join(output_folder, json_filename)
        
        if os.path.exists(output_path):
            continue

        try:
            image_path = os.path.join(image_folder, image_file)
            # 이미지를 RGB로 변환 (투명 배경 등 오류 방지)
            raw_image = Image.open(image_path).convert('RGB')

            # [핵심 1] 유도 질문 (Prompt)
            # 모델에게 "이것은 ~의 일러스트다"라고 운을 떼어주면 더 자세히 설명합니다.
            text = "an detailed illustration of"
            
            inputs = processor(raw_image, text, return_tensors="pt").to(device)

            # [핵심 2] 수다쟁이 모드 설정 (Beam Search)
            out = model.generate(
                **inputs, 
                max_length=80,           # 문장을 길게 쓰도록 허용
                min_length=20,           # 최소 20단어 이상 말하도록 강제
                num_beams=5,             # 5가지 문장을 만들어보고 제일 좋은 것 선택
                repetition_penalty=1.2,  # 같은 단어 반복 금지
                no_repeat_ngram_size=2
            )
            
            # 영어 캡션 디코딩
            caption_en = processor.decode(out[0], skip_special_tokens=True)
            
            # (Tip: 프롬프트 "an detailed illustration of"가 포함되어 나오므로 자연스럽게 번역됩니다)

            # 3. 한국어로 번역
            caption_ko = translator.translate(caption_en)

            # 4. 저장 (BLIP 캡션은 srcText가 아니라 caption 키에 저장)
            new_data = {
                "srcImageFile": image_file,
                "imageInfo": [
                    {BLIP_CAPTION_KEY: caption_ko}
                ]
            }

            with open(output_path, "w", encoding="utf-8-sig") as f:
                json.dump(new_data, f, ensure_ascii=False, indent=4)

        except Exception as e:
            # 이미지가 깨졌거나 문제가 있는 경우 건너뜀
            # print(f"\n[오류] {image_file}: {e}") 
            pass

if __name__ == "__main__":
    # 학습 이미지 캡션 → y_train_new
    generate_new_labels(IMAGE_FOLDER, OUTPUT_FOLDER)
    # 검증 이미지 캡션 → y_val_new (검증도 BLIP 캡션 기준)
    generate_new_labels(VAL_IMAGE_FOLDER, VAL_OUTPUT_FOLDER)
    print("\n모든 작업이 완료되었습니다! y_train_new와 y_val_new 폴더를 확인하세요.")