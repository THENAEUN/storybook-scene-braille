"""유니코드 점자 변환 함수.

화면에 표시할 유니코드 점자 문자열을 만든다. 점자 프린터·촉각 디스플레이 출력은 구현하지 않았다.
braillify는 함수 안에서 import하여, 이 모듈을 import만 해도 설치 여부와 관계없이 실패하지 않게 한다.
두 함수는 원래 app.py와 inference.py의 동작을 각각 그대로 옮긴 것이다.
"""


def convert_to_braille(text):
    """앱용: 줄바꿈을 공백으로 바꾸고 변환한다. 변환 중 오류는 고정 문구로 돌려준다."""
    # 원래 app.py는 braillify를 모듈 맨 위에서 import했다. 설치되지 않은 경우의
    # 시작 시점 실패는 app/app.py의 import가 그대로 유지한다.
    import braillify
    try:
        clean_text = text.replace('\n', ' ').strip()
        if not clean_text: return ""
        return braillify.translate_to_unicode(clean_text)
    except Exception as e:
        return "점자 변환 오류"


def text_to_braille(text):
    """콘솔 시연용: 입력을 그대로 변환하고, 미설치·오류를 문구로 돌려준다."""
    try:
        import braillify
        return braillify.translate_to_unicode(text)
    except ImportError:
        return "[오류] braillify가 설치되지 않았습니다."
    except Exception as e:
        return f"[점자 변환 오류: {e}]"
