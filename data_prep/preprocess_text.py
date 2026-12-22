import os
import json
import sys
import pickle 
from pathlib import Path
from konlpy.tag import Okt 

# 저장소 루트를 import 경로에 추가하여 common 패키지를 사용합니다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.config import BLIP_CAPTION_KEY, PREPROCESSED_PATH, Y_TRAIN_NEW_FOLDER, Y_VAL_NEW_FOLDER

# --- 1. 사용자 설정 ---

# 경로는 common/config.py에서 수정
# [수정 필요 1] y_train_new 폴더 (relabel_blip2.py가 만든 BLIP 캡션 JSON)
y_train_folder = Y_TRAIN_NEW_FOLDER

# [수정 필요 2] y_val_new 폴더 (검증 이미지의 BLIP 캡션 JSON. 검증도 BLIP 캡션 기준)
y_val_folder = Y_VAL_NEW_FOLDER

# [수정 필요 3] 전처리된 결과를 저장할 폴더
output_folder = PREPROCESSED_PATH

# --- 2. KoNLPy 토크나이저 준비 ---
try:
    tokenizer = Okt()
except Exception as e:
    print(f"Okt() 로딩 중 오류: {e}")
    print("KoNLPy 또는 Java(JDK) 설치를 확인하세요.")
    sys.exit(1)

# --- 3. 특수 토큰 정의 ---
PAD_TOKEN = '<pad>' 
START_TOKEN = '<start>' 
END_TOKEN = '<end>' 
UNK_TOKEN = '<unk>' 

# --- 4. y_train에서 설명문 추출 및 토큰화 ---
def load_and_tokenize(folder_path):
    tokenized_captions = []
    filenames = []
    print(f"\n--- 텍스트 로딩 및 토큰화 시작: {folder_path} ---")
    
    try:
        json_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.json')]
        if not json_files:
            print(f"경고: {folder_path}에서 JSON 파일을 찾을 수 없습니다.")
            return [], []
            
        for file_name in json_files:
            file_path = os.path.join(folder_path, file_name)
            try:
                # encoding='utf-8-sig'로 BOM 문제 해결
                with open(file_path, 'r', encoding='utf-8-sig') as f:
                    data = json.load(f)
                    
                    # [중요] relabel_blip2.py가 만든 구조를 읽습니다: imageInfo[0]["caption"]
                    # (동화 원문 srcText는 읽지 않습니다)
                    caption_text = None
                    if 'imageInfo' in data and len(data['imageInfo']) > 0:
                        caption_text = data['imageInfo'][0].get(BLIP_CAPTION_KEY)
                    
                    if caption_text:
                        tokens = tokenizer.morphs(caption_text, norm=True, stem=True)
                        tokens = [START_TOKEN] + tokens + [END_TOKEN]
                        tokenized_captions.append(tokens)
                        filenames.append(file_name.replace('.json', ''))
                    else:
                        print(f"경고: {file_name}에서 'imageInfo[0]['{BLIP_CAPTION_KEY}']' 필드를 찾을 수 없습니다.")
                        
            except Exception as e:
                print(f"파일 처리 중 오류 발생 ({file_name}): {e}")
                
        print(f"총 {len(tokenized_captions)}개의 캡션 토큰화 완료.")
        return tokenized_captions, filenames
        
    except FileNotFoundError:
        print(f"오류: '{folder_path}' 경로를 찾을 수 없습니다. 경로를 확인해주세요.")
        return [], []
    except Exception as e:
        print(f"폴더 처리 중 오류: {e}")
        return [], []

# y_train 데이터로 실행
train_captions_tokenized, train_filenames = load_and_tokenize(y_train_folder)

# --- 5. 단어 사전 (Vocabulary) 구축 ---
if train_captions_tokenized: 
    print("\n--- 단어 사전 구축 시작 (y_train 기준) ---")
    all_tokens = [token for caption in train_captions_tokenized for token in caption]
    
    word_counts = {}
    for token in all_tokens:
        word_counts[token] = word_counts.get(token, 0) + 1

    # [수정] 데이터 양에 따라 min_freq 조절 (1은 모든 단어 포함)
    min_freq = 1 
    vocab = {
        PAD_TOKEN: 0,
        START_TOKEN: 1,
        END_TOKEN: 2,
        UNK_TOKEN: 3,
    }
    idx = 4
    for word, count in word_counts.items():
        if count >= min_freq:
            if word not in vocab: 
                vocab[word] = idx
                idx += 1

    print(f"단어 사전 구축 완료. 총 단어 수 (특수토큰 포함): {len(vocab)}")

    # --- 6. 단어 사전 저장 ---
    os.makedirs(output_folder, exist_ok=True)
    vocab_path = os.path.join(output_folder, "vocab.pkl")
    with open(vocab_path, 'wb') as f:
        pickle.dump(vocab, f)
    print(f"단어 사전 저장 완료: {vocab_path}")

    # --- 7. 정수 인코딩 및 패딩 ---
    def encode_and_pad(tokenized_captions, vocab, max_len=None):
        encoded_captions = []
        if not max_len: 
            max_len = max(len(caption) for caption in tokenized_captions)
            print(f"최대 캡션 길이 발견: {max_len}")
        
        for caption in tokenized_captions:
            encoded = [vocab.get(token, vocab[UNK_TOKEN]) for token in caption]
            
            if len(encoded) > max_len:
                encoded = encoded[:max_len] 
            else:
                encoded = encoded + [vocab[PAD_TOKEN]] * (max_len - len(encoded)) 
                
            padded_caption = encoded
            encoded_captions.append(padded_caption)
            
        return encoded_captions, max_len

    train_captions_padded, max_len_train = encode_and_pad(train_captions_tokenized, vocab)

    # --- 8. Validation 데이터 전처리 (y_val) ---
    val_captions_tokenized, val_filenames = load_and_tokenize(y_val_folder)
    
    if val_captions_tokenized:
        val_captions_padded, _ = encode_and_pad(val_captions_tokenized, vocab, max_len_train)
        print("Validation 데이터 전처리 완료.")

        # --- 9. 최종 결과물 저장 ---
        train_output_path = os.path.join(output_folder, "train_captions_padded.pkl")
        val_output_path = os.path.join(output_folder, "val_captions_padded.pkl")
        train_filenames_path = os.path.join(output_folder, "train_filenames.pkl")
        val_filenames_path = os.path.join(output_folder, "val_filenames.pkl") 

        with open(train_output_path, 'wb') as f:
            pickle.dump(train_captions_padded, f)
        with open(val_output_path, 'wb') as f:
            pickle.dump(val_captions_padded, f)
        with open(train_filenames_path, 'wb') as f:
            pickle.dump(train_filenames, f)
        with open(val_filenames_path, 'wb') as f:
            pickle.dump(val_filenames, f) 
            
        print(f"전처리된 캡션 저장 완료: {output_folder}")

        # --- 10. 예시 출력 ---
        print("\n--- 전처리 예시 (첫 번째 캡션) ---")
        if train_captions_tokenized:
            print(f"원본 (토큰화): {train_captions_tokenized[0]}")
            print(f"변환 (인코딩/패딩): {train_captions_padded[0]}")
    else:
        print("Validation 캡션이 없어 Validation 파일 저장을 건너뜁니다.")
else:
    print("Training 데이터가 없어 전처리를 중단합니다. 'y_train_folder' 경로를 확인하세요.")