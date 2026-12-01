import os
import pickle
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image
import sys

# --- 1. 경로 설정 ---
# [!!! 경로 확인 필요 !!!]
# 2단계에서 'output_folder'로 지정했던 경로와
# 1단계에서 리사이즈된 이미지가 *있는* 경로를 입력하세요.

# 1-1. 전처리된 텍스트 파일(.pkl)이 있는 폴더
PREPROCESSED_PATH = r"D:\workspace\nlp_project\preprocess\preprocess_text"
# 예: r"C:\Users\Naeun\Desktop\MyProject\Data\preprocessed_text"

# 1-2. 리사이즈된 이미지 파일이 있는 폴더
TRAIN_IMAGES_FOLDER = r"D:\workspace\nlp_project\data\3.개방데이터\1.데이터\Training\데이터_정리\X_train" # (리사이즈된 이미지가 덮어써진 폴더)
# 예: r"C:\Users\Naeun\Desktop\MyProject\Data\X_train"
VAL_IMAGES_FOLDER = r"D:\workspace\nlp_project\data\3.개방데이터\1.데이터\Validation\데이터_정리_validation\X_val" # (리사이즈된 이미지가 덮어써진 폴더)
# 예: r"C:\Users\Naeun\Desktop\MyProject\Data\X_val"

# 1-3. pkl 파일들의 전체 경로
VOCAB_PATH = os.path.join(PREPROCESSED_PATH, "vocab.pkl")
TRAIN_CAPTIONS_PATH = os.path.join(PREPROCESSED_PATH, "train_captions_padded.pkl")
TRAIN_FILENAMES_PATH = os.path.join(PREPROCESSED_PATH, "train_filenames.pkl")
VAL_CAPTIONS_PATH = os.path.join(PREPROCESSED_PATH, "val_captions_padded.pkl")
VAL_FILENAMES_PATH = os.path.join(PREPROCESSED_PATH, "val_filenames.pkl")


# --- 2. 이미지 정규화 파이프라인 (Resize는 이미 했으므로 생략) ---
mean = [0.485, 0.456, 0.406]
std = [0.229, 0.224, 0.225]

transform = transforms.Compose([
    transforms.ToTensor(),      # 1. 0~1 스케일링
    transforms.Normalize(mean, std) # 2. 정규화
])

# --- 3. PyTorch Custom Dataset 클래스 정의 ---
class CaptionDataset(Dataset):
    def __init__(self, image_folder, captions_file, filenames_file, transform):
        self.image_folder = image_folder
        self.transform = transform
        
        with open(captions_file, 'rb') as f:
            self.captions_padded = pickle.load(f)
            
        with open(filenames_file, 'rb') as f:
            self.filenames = pickle.load(f)
            
        if len(self.captions_padded) != len(self.filenames):
            print(f"오류: 캡션 개수({len(self.captions_padded)})와 파일명 개수({len(self.filenames)})가 일치하지 않습니다.")
            sys.exit(1)
            
        print(f"데이터셋 로딩 완료: {image_folder}")

    def __len__(self):
        return len(self.captions_padded)

    def __getitem__(self, index):
        caption = torch.tensor(self.captions_padded[index], dtype=torch.long)
        
        # [중요] .JPG 또는 .jpg (대소문자 문제 해결)
        image_filename = self.filenames[index]
        image_path = os.path.join(self.image_folder, image_filename + ".jpg")
        if not os.path.exists(image_path):
             image_path = os.path.join(self.image_folder, image_filename + ".JPG") # .JPG 시도
             if not os.path.exists(image_path):
                 image_path = os.path.join(self.image_folder, image_filename + ".png") # .png 시도
        
        try:
            image = Image.open(image_path).convert("RGB")
            image_tensor = self.transform(image)
        except FileNotFoundError:
            print(f"경고: 이미지 파일을 찾을 수 없습니다 - {image_path}")
            image_tensor = torch.zeros((3, 224, 224)) 
            
        return image_tensor, caption

# --- 4. 메인 코드 실행 ---
if __name__ == "__main__":
    try:
        train_dataset = CaptionDataset(
            image_folder=TRAIN_IMAGES_FOLDER,
            captions_file=TRAIN_CAPTIONS_PATH,
            filenames_file=TRAIN_FILENAMES_PATH,
            transform=transform
        )
        
        val_dataset = CaptionDataset(
            image_folder=VAL_IMAGES_FOLDER,
            captions_file=VAL_CAPTIONS_PATH,
            filenames_file=VAL_FILENAMES_PATH,
            transform=transform
        )
        
        print(f"\n--- 데이터셋 로딩 성공 ---")
        print(f"학습(Train) 데이터 개수: {len(train_dataset)}")
        print(f"검증(Validation) 데이터 개수: {len(val_dataset)}")

        BATCH_SIZE = 32 

        train_loader = DataLoader(
            dataset=train_dataset,
            batch_size=BATCH_SIZE,
            shuffle=True, 
            num_workers=0  # (Windows에서는 0으로 설정하는 것이 안전할 수 있음)
        )

        val_loader = DataLoader(
            dataset=val_dataset,
            batch_size=BATCH_SIZE,
            shuffle=False, 
            num_workers=0
        )

        print(f"\n--- 데이터로더 생성 완료 ---")
        print(f"배치 크기: {BATCH_SIZE}")

        print("\n--- 데이터로더 테스트 (첫 번째 배치) ---")
        images, captions = next(iter(train_loader))
        
        print(f"첫 배치 이미지 텐서 크기 (Batch, Channel, H, W): {images.shape}")
        print(f"첫 배치 캡션 텐서 크기 (Batch, MaxLength): {captions.shape}")
        
    except FileNotFoundError as e:
        print(f"\n오류: 파일 경로를 찾을 수 없습니다. {e}")
        print("스크립트 상단의 경로 변수들을 정확히 수정했는지 확인하세요.")
    except Exception as e:
        print(f"\n데이터셋/로더 생성 중 오류 발생: {e}")