"""로컬 데이터·결과 경로 설정.

아래 Windows 절대 경로는 원래 코드의 실행 맥락을 보존하기 위해 남긴 값이다.
실행 전 본인 환경에 맞게 수정한다. 경로를 정의하기만 하며, import 시 파일 작업은 하지 않는다.
"""
import os
from pathlib import Path

# 저장소 루트와 로컬 .env 위치 (.env는 커밋하지 않는다)
REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = REPO_ROOT / ".env"

# --- 학습·검증 이미지 폴더 (각각 하나) ---
# data_prep/resize_overwrite_all.py가 224×224로 리사이즈하여 덮어쓴 폴더.
# relabel_blip2.py(BLIP 캡션 생성), dataset.py, train.py가 같은 폴더를 읽는다.
# [확인 필요] 원래 파일마다 경로가 달랐다. train.py·relabel_blip2.py의 값을 기준으로 통일했으며,
#   실제 리사이즈된 이미지가 있는 폴더인지 확인해야 한다. 변경 전 값은 docs/CHANGES.md에 있다.
TRAIN_IMAGES_FOLDER = r"D:\workspace\nlp_project\data\Training\X_train"
VAL_IMAGES_FOLDER = r"D:\workspace\nlp_project\data\Validation\데이터_정리_validation\X_val"

# 리사이즈 목표 크기 (가로, 세로)
TARGET_SIZE = (224, 224)

# --- BLIP 캡션 라벨 폴더 (relabel_blip2.py 출력 → preprocess_text.py 입력) ---
# [확인 필요] 원래 relabel_blip2.py는 D:\workspace\nlp_project\y_train_new에 저장하고
#   preprocess_text.py는 D:\workspace\nlp_project\data\y_train_new를 읽었다. 읽는 쪽 값으로 통일했다.
Y_TRAIN_NEW_FOLDER = r"D:\workspace\nlp_project\data\y_train_new"
# BLIP 캡션 JSON에서 캡션을 담는 키: {"imageInfo": [{"caption": "..."}]}
# 동화 원문 키(srcText)와 구분한다.
BLIP_CAPTION_KEY = "caption"
# 검증 이미지의 BLIP 캡션 저장 폴더. [확인 필요] 새로 추가한 경로로, 학습 라벨 폴더와 같은 위치에 두었다.
Y_VAL_NEW_FOLDER = r"D:\workspace\nlp_project\data\y_val_new"

# --- 텍스트 전처리 결과(.pkl)와 학습 가중치 저장 폴더 ---
PREPROCESSED_PATH = r"D:\workspace\nlp_project\preprocess\preprocess_text"
VOCAB_PATH = os.path.join(PREPROCESSED_PATH, "vocab.pkl")
TRAIN_CAPTIONS_PATH = os.path.join(PREPROCESSED_PATH, "train_captions_padded.pkl")
TRAIN_FILENAMES_PATH = os.path.join(PREPROCESSED_PATH, "train_filenames.pkl")
VAL_CAPTIONS_PATH = os.path.join(PREPROCESSED_PATH, "val_captions_padded.pkl")
VAL_FILENAMES_PATH = os.path.join(PREPROCESSED_PATH, "val_filenames.pkl")

# --- organize_files.py: 원본 파일을 이미지/JSON 폴더로 나누어 *이동* ---
ORGANIZE_SOURCE_FOLDER = r"D:\workspace\자연어처리 기말과제\014.동화 삽화 생성 데이터\3.개방데이터\1.데이터\Validation\X_test\VS_01T_의사소통_01S_유아"
ORGANIZE_OUTPUT_BASE_FOLDER = r"D:\workspace\자연어처리 기말과제\014.동화 삽화 생성 데이터\3.개방데이터\1.데이터\Validation\데이터_정리_validation"

# --- app/inference.py 콘솔 시연용 테스트 이미지 ---
INFERENCE_TEST_IMAGE_PATH = r"D:\workspace\nlp_project\data\Validation\데이터_정리_validation\X_val\03_01T_01S_9788959991051_57122.jpg"
