"""Gemini 장면 묘사 프롬프트.

기본 프롬프트는 Streamlit 앱(app/app.py)의 원래 문구이고,
콘솔 시연(app/inference.py)의 원래 문구는 대안 프롬프트로 보존한다.
두 문구의 줄바꿈과 들여쓰기 공백은 원래 f-string과 똑같이 유지한다.
"""

# 기본 Gemini 모델: 앱의 원래 기본값. GEMINI_MODEL 환경변수로 바꿀 수 있다.
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"

# 대안(콘솔 시연) 모델: inference.py의 원래 기본값과 예외 시 대체 모델.
ALT_GEMINI_MODEL = "models/gemini-flash-latest"
ALT_GEMINI_FALLBACK_MODEL = "models/gemini-2.0-flash"

# 기본 프롬프트: 화면 해설사, ~해요체, 2~3문장 (app.py 원문)
DEFAULT_SCENE_PROMPT_TEMPLATE = (
    '\n'
    "    당신은 시각장애 아동을 위한 '화면 해설사'입니다.\n"
    '    \n'
    '    [정보]\n'
    '    - 동화 내용: "{context_text}"\n'
    '    - 첨부된 이미지: 이 동화의 삽화\n'
    '    \n'
    '    [요청]\n'
    '    동화 내용과 이미지를 참고하여, 아이가 이 장면을 머릿속으로 그릴 수 있도록 묘사해주세요.\n'
    '    - 시각적 요소(색감, 표정, 행동, 위치) 위주로 설명하세요.\n'
    '    - 문장은 부드러운 구어체(~해요)로 작성하세요.\n'
    '    - 2~3문장으로 요약하세요.\n'
    '    '
)

# 대안 프롬프트: 동화 삽화 전문 해설사, ~입니다체, 3문장 이내 (inference.py 원문)
ALT_SCENE_PROMPT_TEMPLATE = (
    '\n'
    "        당신은 시각장애 아동을 위한 '동화 삽화 전문 해설사'입니다.\n"
    "        이 이미지는 '전래 동화'의 한 장면입니다. 현대적인 물건(자동차, 스케이트보드, 스마트폰 등)은 나오지 않습니다.\n"
    '        \n'
    '        [동화 내용]\n'
    '        "{story_text}"\n'
    '        \n'
    '        [지시사항]\n'
    "        위 '동화 내용'의 장면을 그린 이 '이미지'를 보고, \n"
    '        아이가 머릿속으로 그림을 그릴 수 있도록 **시각적인 요소**를 구체적으로 묘사해주세요.\n'
    '        \n'
    '        1. **내용 반영:** 동화 내용을 참고하여 캐릭터의 정체(변장, 가면 등)나 상황을 정확히 파악하세요.\n'
    '        2. **시각적 묘사:** 줄거리를 다시 읽어주는 게 아니라, **그림에 보이는** 색깔, 위치, 표정, 행동, 옷차림을 설명해야 합니다.\n'
    '        3. **환각 방지:** 그림의 거친 선이나 패턴을 현대적인 물건으로 착각하지 않도록 주의하세요.\n'
    '        4. **출력:** "~하고 있습니다", "~보입니다"체를 사용하고, 3문장 이내로 작성하세요.\n'
    '        '
)


def build_default_prompt(context_text):
    """앱의 원래 f-string과 같은 문자열을 만든다."""
    return DEFAULT_SCENE_PROMPT_TEMPLATE.format(context_text=context_text)


def build_alt_prompt(story_text):
    """콘솔 시연의 원래 f-string과 같은 문자열을 만든다."""
    return ALT_SCENE_PROMPT_TEMPLATE.format(story_text=story_text)
