import os
import sys
from pathlib import Path
from PIL import Image

# 저장소 루트를 import 경로에 추가하여 common 패키지를 사용합니다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.config import TARGET_SIZE, TRAIN_IMAGES_FOLDER, VAL_IMAGES_FOLDER

# --- 1. 사용자 설정 ---
# [경고] 이 스크립트는 아래 폴더의 원본 파일을 *덮어씁니다*.
# 실행 전 반드시 원본 폴더를 백업(복사)하세요!

# [수정 필요 1·2] X_train / X_val 이미지 폴더 경로는 common/config.py에서 수정
# (224×224 리사이즈 결과가 덮어써지는 폴더. 학습·BLIP 라벨 생성도 같은 폴더를 읽음)
x_train_folder = TRAIN_IMAGES_FOLDER
x_val_folder = VAL_IMAGES_FOLDER

# [수정 필요 3] 목표 이미지 크기 (가로, 세로): common/config.py의 TARGET_SIZE = (224, 224)

# --- 2. 리사이즈 함수 정의 ---
def resize_images_in_folder(folder_path):
    """
    지정된 폴더 내의 모든 이미지를 TARGET_SIZE로 리사이즈하여 덮어씁니다.
    """
    print(f"\n--- {folder_path} 폴더의 이미지 리사이즈 작업 시작 ---")
    
    try:
        image_files = os.listdir(folder_path)
        resized_count = 0
        error_count = 0
        
        for file_name in image_files:
            # 이미지 파일인지 확인
            if file_name.lower().endswith(('.jpg', '.jpeg', '.png')):
                source_file_path = os.path.join(folder_path, file_name)
                
                try:
                    with Image.open(source_file_path) as img:
                        img_rgb = img.convert("RGB")
                        
                        if img_rgb.size == TARGET_SIZE:
                            resized_count += 1
                            continue
                            
                        img_resized = img_rgb.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
                        img_resized.save(source_file_path) # *같은 경로에 덮어쓰기*
                        resized_count += 1
                        
                except Exception as e:
                    print(f"파일 처리 중 오류 발생 ({file_name}): {e}")
                    error_count += 1
        
        print(f"총 {resized_count}개의 이미지 크기를 {TARGET_SIZE}로 덮어썼습니다.")
        if error_count > 0:
            print(f"{error_count}개의 파일에서 오류가 발생했습니다.")

    except FileNotFoundError:
        print(f"오류: '{folder_path}' 경로를 찾을 수 없습니다. 경로를 확인해주세요.")
    except Exception as e:
        print(f"전체 작업 중 오류가 발생했습니다: {e}")

# --- 3. 메인 코드 실행 ---
if __name__ == "__main__":
    # Pillow 라이브러리 확인
    try:
        from PIL import Image
    except ImportError:
        print("Pillow 라이브러리가 설치되지 않았습니다.")
        print("가상환경에서 'pip install pillow'를 실행하세요.")
        sys.exit(1)
    
    # X_train 폴더 실행
    resize_images_in_folder(x_train_folder)
    
    # X_val 폴더 실행
    resize_images_in_folder(x_val_folder)
    
    print("\n--- 모든 리사이즈 작업 완료 ---")