import os
import shutil

# --- 1. 사용자 설정 ---

# [수정 필요 1] 원본 파일이 섞여있는 폴더 경로
# (예: 'D:/.../01.원천데이터')
source_folder = r"D:\workspace\자연어처리 기말과제\014.동화 삽화 생성 데이터\3.개방데이터\1.데이터\Validation\X_test\VS_01T_의사소통_01S_유아"

# [수정 필요 2] 분리된 파일들을 저장할 상위 폴더 경로
# (예: 'D:/.../데이터_정리')
output_base_folder = r"D:\workspace\자연어처리 기말과제\014.동화 삽화 생성 데이터\3.개방데이터\1.데이터\Validation\데이터_정리_validation"

# --- 2. 저장할 새 폴더 이름 정의 ---
x_train_folder_path = os.path.join(output_base_folder, "X_train") # JPG 파일이 저장될 곳
y_train_folder_path = os.path.join(output_base_folder, "y_train") # JSON 파일이 저장될 곳

# --- 3. 새 폴더 생성 ---
os.makedirs(x_train_folder_path, exist_ok=True)
os.makedirs(y_train_folder_path, exist_ok=True)
print(f"폴더 생성 완료: {x_train_folder_path}")
print(f"폴더 생성 완료: {y_train_folder_path}")

# --- 4. 파일 분리 및 이동 ---
try:
    # 원본 폴더의 모든 파일 목록을 가져옴
    all_files = os.listdir(source_folder)
    
    jpg_count = 0
    json_count = 0
    
    for file_name in all_files:
        # 원본 파일의 전체 경로
        source_file_path = os.path.join(source_folder, file_name)
        
        # 파일일 경우에만 처리
        if os.path.isfile(source_file_path):
            
            # 파일 확장자가 .jpg 또는 .jpeg 인 경우 (대소문자 구분 안 함)
            if file_name.lower().endswith(('.jpg', '.jpeg')):
                # X_train 폴더로 이동
                dest_file_path = os.path.join(x_train_folder_path, file_name)
                shutil.move(source_file_path, dest_file_path)
                jpg_count += 1
            
            # 파일 확장자가 .json 인 경우 (대소문자 구분 안 함)
            elif file_name.lower().endswith('.json'):
                # y_train 폴더로 이동
                dest_file_path = os.path.join(y_train_folder_path, file_name)
                shutil.move(source_file_path, dest_file_path)
                json_count += 1
                
    print(f"\n파일 이동 완료!")
    print(f"총 {jpg_count}개의 JPG 파일이 X_train 폴더로 이동했습니다.")
    print(f"총 {json_count}개의 JSON 파일이 y_train 폴더로 이동했습니다.")

except FileNotFoundError:
    print(f"오류: 'source_folder' 경로를 찾을 수 없습니다. 경로를 확인해주세요.")
except Exception as e:
    print(f"오류가 발생했습니다: {e}")