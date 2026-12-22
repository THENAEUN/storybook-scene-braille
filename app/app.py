import sys
from pathlib import Path

# 저장소 루트를 import 경로에 추가하여 common 패키지를 사용합니다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from PIL import Image
import google.generativeai as genai
import braillify  # noqa: F401 (원래처럼 미설치 시 앱 시작 단계에서 실패)
import time
import json
import os
import io
from dotenv import load_dotenv

from common.braille import convert_to_braille
from common.config import ENV_FILE
from common.prompts import APP_GEMINI_MODEL, build_scene_prompt

# --- 1. 설정 ---
# API 키는 저장소 루트의 로컬 .env 또는 환경변수에서 읽습니다.
load_dotenv(ENV_FILE)
API_KEY = os.environ.get("GEMINI_API_KEY", "")

st.set_page_config(page_title="AI 점자 동화책 생성기", page_icon="📚", layout="wide")

# Gemini 설정
if not API_KEY:
    st.error("GEMINI_API_KEY를 환경변수 또는 로컬 .env 파일에 설정해 주세요.")
    st.stop()

try:
    genai.configure(api_key=API_KEY)
    # 원본 모델을 기본값으로 유지하며 환경변수로 변경할 수 있습니다.
    model = genai.GenerativeModel(os.environ.get("GEMINI_MODEL", APP_GEMINI_MODEL))
except Exception as e:
    st.error(f"API 설정 오류: {e}")
    st.stop()

# --- 2. 스타일 (CSS) ---
st.markdown("""
    <style>
    .main-title { font-size: 2.5rem; color: #FF6F61; font-weight: bold; margin-bottom: 10px; text-align: center; }
    
    /* 동화책 텍스트 스타일 */
    .story-box { 
        background-color: #FFFBE6; 
        padding: 15px; 
        border-radius: 10px; 
        border-left: 5px solid #FFD700;
        color: #4A4A4A; 
        font-family: 'KoPub Batang', serif;
        margin-bottom: 10px;
    }
    
    /* AI 해설 스타일 */
    .ai-box {
        background-color: #E3F2FD;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #2196F3;
        color: #0D47A1;
        font-size: 0.95rem;
        margin-bottom: 10px;
    }

    /* 점자 스타일 */
    .braille-box { 
        background-color: #333; 
        color: white; 
        padding: 15px; 
        border-radius: 10px; 
        font-size: 1.4rem; 
        letter-spacing: 1px; 
        line-height: 1.6;
        word-break: break-all;
    }
    </style>
""", unsafe_allow_html=True)

# --- 3. 핵심 함수들 ---

# (1) 점자 변환 함수: common/braille.py의 convert_to_braille 사용

# (2) JSON에서 텍스트 추출 함수 (구조 탐색 강화)
def extract_text_from_json(json_file):
    try:
        # 파일 포인터를 처음으로 되돌림
        json_file.seek(0)
        data = json.load(json_file)
        
        # 1순위: 사용자가 보여준 데이터 구조 (imageInfo -> [0] -> srcText)
        if "imageInfo" in data and isinstance(data["imageInfo"], list):
            if len(data["imageInfo"]) > 0 and "srcText" in data["imageInfo"][0]:
                return data["imageInfo"][0]["srcText"]
        
        # 2순위: 일반적인 키 값 탐색
        for key in ['text', 'sentence', 'caption', 'description', 'content']:
            if key in data:
                return data[key]
                
        return "(텍스트를 찾을 수 없음)"
    except Exception as e:
        return f"JSON 오류: {e}"

# (3) [핵심] Gemini를 이용한 이미지 캡셔닝 생성
def generate_scene_description(image, context_text):
    """
    이미지와 원본 텍스트를 함께 제공하여, 시각장애 아동을 위한 상황 묘사를 생성합니다.
    """
    # 기본 프롬프트 APP_PROMPT(화면 해설사, ~해요체 2~3문장): common/prompts.py
    # 대안 콘솔 프롬프트(동화 삽화 전문 해설사)는 build_scene_prompt(context_text, kind="console")
    prompt = build_scene_prompt(context_text)
    
    try:
        # Gemini 1.5 Flash 등은 이미지와 텍스트 리스트를 입력으로 받음
        response = model.generate_content([prompt, image])
        return response.text.strip()
    except Exception as e:
        return f"AI 분석 실패: {e}"

# --- 4. 메인 화면 구성 ---

st.markdown('<div class="main-title">📚 AI 점자 동화책 생성기</div>', unsafe_allow_html=True)
st.info("폴더 내의 **이미지(.jpg)**와 **데이터(.json)** 파일을 모두 선택하여 아래에 드래그하세요.")

# 파일 업로더
uploaded_files = st.file_uploader(
    "파일 일괄 업로드", 
    accept_multiple_files=True, 
    type=['png', 'jpg', 'jpeg', 'json']
)

if uploaded_files:
    # 1. 파일 짝 맞추기 (Matching)
    data_pairs = {}
    
    for file in uploaded_files:
        filename = file.name
        name, ext = os.path.splitext(filename)
        
        if name not in data_pairs:
            data_pairs[name] = {'image': None, 'json_file': None}
            
        if ext.lower() in ['.jpg', '.jpeg', '.png']:
            data_pairs[name]['image'] = Image.open(file)
        elif ext.lower() == '.json':
            data_pairs[name]['json_file'] = file

    # 짝이 완성된 데이터만 필터링 및 정렬
    valid_names = sorted([n for n in data_pairs.keys() if data_pairs[n]['image'] and data_pairs[n]['json_file']])
    
    st.divider()
    st.subheader(f"총 {len(valid_names)}개의 장면을 변환합니다.")

    # 2. 순차적으로 처리 및 출력
    for name in valid_names:
        item = data_pairs[name]
        image = item['image']
        json_file = item['json_file']
        
        # (A) JSON에서 원본 텍스트 추출
        original_text = extract_text_from_json(json_file)
        
        with st.container():
            col1, col2 = st.columns([1, 1.5])
            
            # 왼쪽: 이미지
            with col1:
                st.image(image, use_container_width=True)
                st.caption(f"파일명: {name}")
            
            # 오른쪽: 텍스트 및 점자 결과
            with col2:
                # 1. 원본 동화 내용 표시
                st.markdown("**📖 원본 동화 내용**")
                st.markdown(f'<div class="story-box">{original_text}</div>', unsafe_allow_html=True)
                
                # 2. AI 이미지 분석 (버튼을 누르지 않아도 자동 실행 or 버튼으로 제어)
                # API 비용 절약을 위해 버튼으로 제어하는 것을 추천하지만, 자동화를 원하시면 버튼 제거 가능
                if st.button(f"✨ AI 장면 해설 생성 ({name})", key=f"btn_{name}"):
                    with st.spinner("AI가 그림을 보고 있어요..."):
                        # Gemini 호출
                        ai_description = generate_scene_description(image, original_text)
                        
                        # 점자 변환
                        braille_result = convert_to_braille(ai_description)
                        
                        # 결과 출력
                        st.markdown("**🤖 AI 장면 묘사**")
                        st.markdown(f'<div class="ai-box">{ai_description}</div>', unsafe_allow_html=True)
                        
                        st.markdown("**⠇ 점자 번역**")
                        st.markdown(f'<div class="braille-box">{braille_result}</div>', unsafe_allow_html=True)
                else:
                    st.write("👆 버튼을 누르면 AI 해설과 점자가 생성됩니다.")

        st.divider()

else:
    # 대기 화면
    st.markdown("""
    <div style='text-align: center; color: #888; margin-top: 50px;'>
        <h3>📂 파일을 업로드하면 이곳에 점자 동화책이 펼쳐집니다.</h3>
    </div>
    """, unsafe_allow_html=True)
