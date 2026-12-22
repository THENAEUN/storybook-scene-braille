import os
import sys
from pathlib import Path

# 저장소 루트를 import 경로에 추가하여 common 패키지를 사용합니다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import google.generativeai as genai
from PIL import Image
from dotenv import load_dotenv

from common.braille import text_to_braille
from common.config import ENV_FILE, INFERENCE_TEST_IMAGE_PATH
from common.prompts import CONSOLE_GEMINI_FALLBACK_MODEL, CONSOLE_GEMINI_MODEL, build_scene_prompt

load_dotenv(ENV_FILE)

# --- 1. 설정 ---
# [수정 필요] 테스트 이미지 경로는 common/config.py에서 본인 경로로 수정
TEST_IMAGE_PATH = INFERENCE_TEST_IMAGE_PATH

# [핵심] 이 그림과 관련된 '동화 내용'을 여기에 적어주세요. (AI에게 주는 힌트)
STORY_CONTEXT = """
늑대는 꾀를 내어 토끼 가면을 쓰고 흔들 의자에 앉아 아이들을 기다렸어요.
아무것도 모르는 아이는 문을 열고 들어오려 하고 있어요.
"""

# API 키는 로컬 .env 또는 환경변수에서 읽습니다.
API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Gemini 설정
if not API_KEY:
    raise SystemExit("GEMINI_API_KEY를 환경변수 또는 로컬 .env 파일에 설정해 주세요.")
genai.configure(api_key=API_KEY)

# 원본 모델 기본값을 유지하며 GEMINI_MODEL로 변경할 수 있습니다.
try:
    model = genai.GenerativeModel(os.environ.get('GEMINI_MODEL', CONSOLE_GEMINI_MODEL))
except:
    model = genai.GenerativeModel(CONSOLE_GEMINI_FALLBACK_MODEL)

# --- 2. 점자 변환 함수: common/braille.py의 text_to_braille 사용 ---

# --- 3. 캡션 생성 함수 (문맥 반영 & 환각 방지) ---
def generate_context_aware_caption(image_path, story_text):
    try:
        img = Image.open(image_path)
        
        # [프롬프트 업그레이드] 내용은 참고만 하고, '시각적 묘사'에 집중하도록 지시
        # 기본 프롬프트 APP_PROMPT(화면 해설사, ~해요체 2~3문장): common/prompts.py
        # 원래 이 시연이 쓰던 프롬프트는 build_scene_prompt(story_text, kind="console")
        prompt = build_scene_prompt(story_text)
        
        response = model.generate_content([prompt, img])
        return response.text.strip()

    except Exception as e:
        return f"오류 발생: {e}"

# --- 4. 메인 실행 ---
if __name__ == "__main__":
    print(f"\n========== [최종 시스템 시연: 문맥 인식 캡셔닝] ==========")
    print(f"이미지: {TEST_IMAGE_PATH}")
    print(f"참고 문맥: \"{STORY_CONTEXT.strip()}\"")
    print("\n분석 중... (AI가 동화 내용과 그림을 매칭하고 있습니다)")
    
    # 1. 캡션 생성
    caption = generate_context_aware_caption(TEST_IMAGE_PATH, STORY_CONTEXT)
    
    print(f"\n[생성된 한국어 묘사]:")
    print(f"\"{caption}\"")
    
    # 2. 점자 변환
    if "오류" not in caption:
        braille_code = text_to_braille(caption)
        print(f"\n[점자 변환 결과]:")
        print(f"{braille_code}")
    
    print("\n========================================================")