# 변경 내역

## 2026.12.21 폴더 구조 정리

목표는 구조 정리이며, 아래 "의도한 동작 변경"에 적은 항목 외에는 동작을 바꾸지 않았다. 실제 Gemini 호출·BLIP 라벨 생성·학습은 실행하지 않았다.

### 폴더 이동

| 이전 | 이후 |
|---|---|
| app.py | app/app.py |
| inference.py | app/inference.py |
| organize_files.py | data_prep/organize_files.py |
| resize_overwrite_all.py | data_prep/resize_overwrite_all.py |
| relabel_blip2.py | data_prep/relabel_blip2.py |
| preprocess_text.py | data_prep/preprocess_text.py |
| dataset.py | training/dataset.py |
| train.py | training/train.py |

앱 실행 명령은 `python -m streamlit run app/app.py`로 바뀌었다. 각 스크립트는 저장소 루트를 import 경로에 추가하여 `common`을 사용한다. `.env`는 이전과 같이 저장소 루트에서 읽는다. train.py는 `from training.dataset import CaptionDataset`으로 Dataset을 가져온다.

### common으로 모은 것

- `common/prompts.py`
  - 기본 프롬프트 `CONSOLE_PROMPT`: inference.py의 '동화 삽화 전문 해설사' 프롬프트(내용 반영, 시각 묘사, 환각 방지, ~입니다체 3문장 이내). `DEFAULT_PROMPT_KIND = "console"`.
  - 대안 프롬프트 `APP_PROMPT`: app.py의 원래 '화면 해설사' 프롬프트(~해요체, 2~3문장). `build_scene_prompt(text, kind="app")`로 사용할 수 있다.
  - 두 프롬프트의 줄바꿈·들여쓰기 공백까지 원래 f-string과 같은 문자열이 만들어지는 것을 비교로 확인했다.
  - 모델 기본값은 각 파일의 원래 값을 유지한다: 앱 `APP_GEMINI_MODEL = "gemini-2.5-flash"`, 콘솔 `CONSOLE_GEMINI_MODEL = "models/gemini-flash-latest"`(예외 시 `models/gemini-2.0-flash`). `GEMINI_MODEL` 환경변수 처리는 그대로다.
- `common/braille.py`
  - `convert_to_braille`(app.py 원래 함수)와 `text_to_braille`(inference.py 원래 함수)를 각각 옮겼다.
  - braillify는 함수 안에서 import한다. app/app.py는 원래처럼 맨 위에서도 braillify를 import하여, 미설치 시 시작 단계에서 실패하는 동작을 유지한다.
- `common/config.py`
  - 파일마다 흩어져 있던 Windows 절대 경로, 리사이즈 크기 `(224, 224)`, BLIP 캡션 키 `caption`, 로컬 `.env` 위치.
  - `extract_text_from_json`은 앱 입력 처리이므로 app/app.py에 남겼다.

### 경로 통일 ("확인 필요")

학습·검증 이미지 경로를 `TRAIN_IMAGES_FOLDER`, `VAL_IMAGES_FOLDER` 하나씩으로 통일했다. 224×224 리사이즈 폴더로 가정하며, resize_overwrite_all.py·relabel_blip2.py·dataset.py·train.py가 같은 값을 쓴다. 원래는 파일마다 값이 달랐으므로 실제 폴더를 확인해야 한다.

| 용도 | 통일한 값 | 변경 전 다른 값 |
|---|---|---|
| 학습 이미지 | `D:\workspace\nlp_project\data\Training\X_train` (train.py·relabel_blip2.py 값) | dataset.py: `D:\workspace\nlp_project\data\3.개방데이터\1.데이터\Training\데이터_정리\X_train`<br>resize_overwrite_all.py: `D:\workspace\자연어처리 기말과제\014.동화 삽화 생성 데이터\3.개방데이터\1.데이터\Training\데이터_정리\X_train` |
| 검증 이미지 | `D:\workspace\nlp_project\data\Validation\데이터_정리_validation\X_val` (train.py 값) | dataset.py: `D:\workspace\nlp_project\data\3.개방데이터\1.데이터\Validation\데이터_정리_validation\X_val`<br>resize_overwrite_all.py: `D:\workspace\자연어처리 기말과제\014.동화 삽화 생성 데이터\3.개방데이터\1.데이터\Validation\데이터_정리_validation\X_val` |
| 학습 BLIP 라벨 | `D:\workspace\nlp_project\data\y_train_new` (preprocess_text.py 값) | relabel_blip2.py 출력: `D:\workspace\nlp_project\y_train_new` |
| 검증 BLIP 라벨 | `D:\workspace\nlp_project\data\y_val_new` (새 경로) | preprocess_text.py는 원래 `...\Validation\데이터_정리_validation\y_val`(동화 원문 JSON)을 읽었다 |

### 의도한 동작 변경 (요청 사항)

- 앱 프롬프트 통일 (PR #1 후속 수정)
  - app/app.py도 app/inference.py와 같은 기본 프롬프트 `CONSOLE_PROMPT`를 쓴다. 따라서 앱의 묘사 문체가 이전의 ~해요체 2~3문장에서 ~입니다체 3문장 이내로 바뀐다.
  - 이 프롬프트는 이미지를 '전래 동화'의 한 장면이라고 전제하고 현대적인 물건이 나오지 않는다고 안내한다. 전래 동화가 아닌 삽화에는 맞지 않을 수 있으며, 실제 응답 품질은 확인하지 않았다.

- relabel_blip2.py
  - BLIP 한국어 캡션을 `imageInfo[0]["srcText"]` 대신 `imageInfo[0]["caption"]`에 저장한다. 동화 원문 키와 생성 캡션을 구분하기 위해서다.
  - `generate_new_labels(image_folder, output_folder)`로 폴더를 인자로 받게 하고, 학습 이미지(→ `y_train_new`)에 이어 검증 이미지(→ `y_val_new`)에도 캡션을 만든다. 모델 설정·생성 파라미터·번역·기존 파일 건너뛰기는 그대로다.
- preprocess_text.py
  - `imageInfo[0]["caption"]`을 읽는다. 검증 데이터도 `y_val_new`의 BLIP 캡션을 사용한다. 따라서 학습과 검증이 같은 종류의 라벨로 평가된다.
  - `srcText`로 저장된 이전 `y_train_new` 파일은 경고와 함께 건너뛰므로, 라벨을 다시 생성해야 한다. relabel_blip2.py는 출력 파일이 이미 있으면 건너뛰므로, 다시 만들 때는 이전 파일을 다른 곳으로 옮긴 뒤 실행한다.

### 테스트

- 기존 6개 테스트는 새 경로(app/app.py 등)를 보도록 경로만 고쳤고, 검사 내용은 유지했다.
- 추가: 기본(`console`)·대안(`app`) 프롬프트 구분, 스크립트에 프롬프트·점자 함수 사본이 없는지, 점자 함수 동작(가짜 braillify 사용), 절대 경로가 config에만 있는지, BLIP 캡션 키와 검증 캡션 생성 연결.
- 외부 통신·모델 다운로드·데이터 작업 없이 `python -m unittest discover -s tests`로 실행한다.
