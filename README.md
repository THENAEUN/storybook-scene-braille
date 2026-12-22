# 동화 삽화 해설·점자 변환 프로그램

시각장애 아동이 동화책의 그림에 담긴 장면을 이해하도록, 삽화를 설명하는 한국어 문장과 그 문장의 유니코드 점자를 제공하는 개인 프로젝트입니다.

동화 본문을 반복하는 대신 그림 속 인물의 표정·행동·위치·색감 등을 설명하는 것을 목표로 합니다. 기획부터 구현까지 본인이 전 과정을 진행했습니다.

## 실행 앱의 동작

1. 같은 이름의 이미지와 JSON을 함께 업로드합니다. 예: `page001.jpg`와 `page001.json`.
2. JSON에서 원본 동화 텍스트를 읽습니다.
3. 장면별 버튼을 누르면 Gemini에 삽화와 동화 문맥을 함께 전달합니다.
4. 생성된 한국어 묘사문을 `braillify.translate_to_unicode()`로 변환합니다.
5. 화면에서 이미지, 원문, AI 묘사, 유니코드 점자를 확인합니다.

현재 `app/app.py`는 이미지와 JSON 한 쌍이 있어야 처리합니다. 이미지에서 글자를 추출하는 OCR과 PDF 직접 입력은 이 코드에 포함되지 않습니다. 점자 출력은 화면의 유니코드 문자열이며, 점자 프린터·촉각 디스플레이 연동을 구현한 것은 아닙니다.

## 폴더와 파일별 역할

```text
app/        실행 앱과 콘솔 시연 (Gemini 장면 묘사 + 유니코드 점자)
data_prep/  데이터 정리·리사이즈·BLIP 라벨 생성·텍스트 전처리
training/   ResNet50–Transformer 캡셔닝 Dataset과 학습 코드
common/     공용 프롬프트·점자 변환 함수·경로 설정
tests/      외부 통신 없는 기본 검사
```

| 파일 | 역할 |
|---|---|
| [app/app.py](app/app.py) | Streamlit 실행 앱. 파일 짝 맞추기, 동화 텍스트 읽기, Gemini 장면 묘사, 점자 표시 |
| [app/inference.py](app/inference.py) | 한 장의 이미지와 수동 입력한 동화 문맥을 사용하는 콘솔 시연 |
| [data_prep/organize_files.py](data_prep/organize_files.py) | 이미지와 JSON을 지정 폴더로 이동하는 데이터 정리 코드 |
| [data_prep/resize_overwrite_all.py](data_prep/resize_overwrite_all.py) | 학습·검증 이미지를 224×224로 리사이즈하여 같은 파일에 덮어쓰는 코드 |
| [data_prep/relabel_blip2.py](data_prep/relabel_blip2.py) | BLIP Large로 학습·검증 이미지의 영어 캡션을 생성하고 한국어로 번역하여 `y_train_new`·`y_val_new`에 JSON 라벨 저장 |
| [data_prep/preprocess_text.py](data_prep/preprocess_text.py) | BLIP 캡션의 KoNLPy Okt 토큰화, 어휘 사전, 정수 인코딩·패딩, pickle 저장 |
| [training/dataset.py](training/dataset.py) | 이미지·캡션을 묶는 PyTorch Dataset |
| [training/train.py](training/train.py) | ResNet50 인코더와 Transformer 디코더의 캡셔닝 모델 학습 코드 |
| [common/prompts.py](common/prompts.py) | Gemini 프롬프트와 모델명. 앱과 콘솔 시연 모두 기본 프롬프트 `APP_PROMPT`('화면 해설사': 시각 요소 위주, ~해요체 2~3문장)를 쓰고, 콘솔 시연의 원래 '동화 삽화 전문 해설사' 프롬프트(내용 반영·시각 묘사·환각 방지, ~입니다체 3문장 이내)는 대안 `CONSOLE_PROMPT`로 남김. 모델 기본값은 앱 `gemini-2.5-flash`, 콘솔 `models/gemini-flash-latest` |
| [common/braille.py](common/braille.py) | 앱용 `convert_to_braille`, 콘솔 시연용 `text_to_braille` |
| [common/config.py](common/config.py) | 데이터·전처리·학습 경로, 리사이즈 크기, BLIP 캡션 키 |

파일명 `relabel_blip2.py`와 달리 실제 로드하는 모델은 `Salesforce/blip-image-captioning-large`이며 BLIP-2가 아닙니다.

Gemini 앱과 자체 캡셔닝 모델 학습 코드는 별도 실행 경로입니다. 현재 앱이 `caption_model.pth`를 불러오거나 자체 모델과 Gemini를 결합한다고 해석하지 않습니다. 학습 완료·모델 성능·각 접근의 개발 순서는 추가 확인이 필요합니다.

## 앱 설치와 실행

새 실행 환경은 Python 3.11 이상을 권장합니다. 아래 설치 목록은 제공된 코드의 import를 바탕으로 정리한 것이며, 원래 개발 환경의 버전 잠금 파일은 아닙니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

저장소 루트의 로컬 `.env`를 열어 `GEMINI_API_KEY`에 본인의 새 키를 입력합니다. `.env`는 Git 추적에서 제외되어 있습니다. `GEMINI_MODEL`은 계정에서 사용할 수 있는 모델명으로 변경할 수 있습니다.

```bash
python -m streamlit run app/app.py
```

이 코드는 원래의 `google.generativeai` 호출 방식을 유지합니다. 해당 SDK는 공식 저장소에서 deprecated로 안내되므로, 최신 SDK로의 이행은 별도 작업입니다. API 키·모델 접근 권한·라이브러리 호환성은 실행 환경에서 확인해야 합니다.

## 입력 예시

다음 JSON 형식을 읽을 수 있습니다. [examples/page001.json](examples/page001.json)은 설명용 가상 문장을 담은 형식 예시입니다.

```json
{
  "imageInfo": [
    { "srcText": "숲길을 걷던 아이가 작은 새를 만났어요." }
  ]
}
```

본인이 사용할 수 있는 삽화를 `page001.jpg`로 준비하여 JSON과 함께 업로드합니다. 저작권이 있는 동화책 이미지·원본 데이터는 이 저장소에 포함하지 않았습니다. JSON의 `text`, `sentence`, `caption`, `description`, `content` 키도 대체 입력으로 읽습니다.

## 학습·라벨 생성 코드

실험 코드를 실행하려면 추가 의존성을 설치하고 [common/config.py](common/config.py)의 경로를 본인 환경에 맞게 수정해야 합니다. 기존 Windows 절대 경로는 원래 코드의 실행 맥락을 보존하기 위해 남겼습니다. 학습·검증 이미지 폴더는 각각 하나(`TRAIN_IMAGES_FOLDER`, `VAL_IMAGES_FOLDER`)이며 224×224로 리사이즈된 폴더로 가정합니다. 원래 파일마다 경로가 달랐던 곳은 "확인 필요"로 표시했습니다.

스크립트는 저장소 루트에서 경로를 지정하여 실행합니다. 각 스크립트가 저장소 루트를 import 경로에 추가하여 `common`을 사용합니다.

```bash
python data_prep/relabel_blip2.py     # 예시: 학습·검증 이미지 BLIP 캡션 생성 (모델 다운로드 발생)
python training/train.py              # 예시: 학습 (전처리 pickle 필요)
```

BLIP 캡션은 `{"imageInfo": [{"caption": "..."}]}` 형태로 저장되며, `preprocess_text.py`는 학습(`y_train_new`)과 검증(`y_val_new`) 모두 이 `caption` 키를 읽습니다. 동화 원문 키 `srcText`로 저장된 이전 라벨 파일은 읽지 않으므로 다시 생성해야 합니다. 학습 데이터, pickle 전처리 결과, 학습 가중치는 첨부 ZIP에 없습니다.

```bash
python -m pip install -r requirements-training.txt
```

KoNLPy Okt에는 Java 환경이 필요할 수 있습니다. Torch와 Torchvision은 사용할 CPU·GPU 환경에 맞는 조합을 설치합니다. 일부 스크립트는 import만 해도 초기화·파일 작업이 발생하므로 코드 검토 도구에서 일괄 import하지 않습니다.

`organize_files.py`는 원본을 이동하고 `resize_overwrite_all.py`는 원본 이미지를 덮어씁니다. 실행할 때는 복사한 데이터로 작업해야 합니다.

## 확인한 범위와 남은 정보

- 사용자 확인: 개인 프로젝트이며 기획부터 구현까지 전 과정 담당.
- 코드 확인: Gemini 기반 묘사·유니코드 점자 표시, BLIP 라벨 생성 코드, ResNet50–Transformer 학습 코드.
- 업로드 준비 검증: Python 구문, JSON 텍스트 추출, 하드코딩된 Google API 키 제거, Git 제외 규칙.
- 미검증: 실제 Gemini 요청, 학습 재현, 묘사 정확도, 점역 품질, 시각장애 아동 대상 사용성, 점자 하드웨어 연동.
- 추가 확인: 개발 기간, 데이터셋의 정확한 출처·버전, 개발 중 겪은 어려움과 접근 변경 순서, 개발 보조 AI 활용.

상세 기록은 [docs/PROJECT_RECORD.md](docs/PROJECT_RECORD.md), 코드 정리 내역은 [docs/PREPARATION.md](docs/PREPARATION.md), 폴더 구조 정리 변경 내역은 [docs/CHANGES.md](docs/CHANGES.md), GitHub 업로드 절차는 [docs/UPLOAD.md](docs/UPLOAD.md)에 있습니다.

## 참고 문서

- [Gemini 구형 SDK 공식 저장소](https://github.com/google-gemini/deprecated-generative-ai-python)
- [Gemini API 키 관리](https://ai.google.dev/gemini-api/docs/api-key)
- [Braillify API](https://braillify.kr/docs/api)

저장소 공개와 오픈소스 이용 허락은 별도입니다. 라이선스는 소유자가 결정하기 전까지 임의로 추가하지 않았습니다.
