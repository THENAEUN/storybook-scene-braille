import os
import google.generativeai as genai
from PIL import Image
import sys
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).with_name(".env"))

# --- 1. 설정 ---
# [수정 필요] 테스트 이미지 경로 (본인 경로로 수정)
TEST_IMAGE_PATH = r"D:\workspace\nlp_project\data\Validation\데이터_정리_validation\X_val\03_01T_01S_9788959991051_57122.jpg"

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
    model = genai.GenerativeModel(os.environ.get('GEMINI_MODEL', 'models/gemini-flash-latest'))
except:
    model = genai.GenerativeModel('models/gemini-2.0-flash')

# --- 2. 점자 변환 함수 ---
def text_to_braille(text):
    try:
        import braillify
        return braillify.translate_to_unicode(text)
    except ImportError:
        return "[오류] braillify가 설치되지 않았습니다."
    except Exception as e:
        return f"[점자 변환 오류: {e}]"

# --- 3. 캡션 생성 함수 (문맥 반영 & 환각 방지) ---
def generate_context_aware_caption(image_path, story_text):
    try:
        img = Image.open(image_path)
        
        # [프롬프트 업그레이드] 내용은 참고만 하고, '시각적 묘사'에 집중하도록 지시
        prompt = f"""
        당신은 시각장애 아동을 위한 '동화 삽화 전문 해설사'입니다.
        이 이미지는 '전래 동화'의 한 장면입니다. 현대적인 물건(자동차, 스케이트보드, 스마트폰 등)은 나오지 않습니다.
        
        [동화 내용]
        "{story_text}"
        
        [지시사항]
        위 '동화 내용'의 장면을 그린 이 '이미지'를 보고, 
        아이가 머릿속으로 그림을 그릴 수 있도록 **시각적인 요소**를 구체적으로 묘사해주세요.
        
        1. **내용 반영:** 동화 내용을 참고하여 캐릭터의 정체(변장, 가면 등)나 상황을 정확히 파악하세요.
        2. **시각적 묘사:** 줄거리를 다시 읽어주는 게 아니라, **그림에 보이는** 색깔, 위치, 표정, 행동, 옷차림을 설명해야 합니다.
        3. **환각 방지:** 그림의 거친 선이나 패턴을 현대적인 물건으로 착각하지 않도록 주의하세요.
        4. **출력:** "~하고 있습니다", "~보입니다"체를 사용하고, 3문장 이내로 작성하세요.
        """
        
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