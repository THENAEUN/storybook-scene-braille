import os
import pickle
import sys
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import models
from torchvision import transforms
from PIL import Image
from dataset import CaptionDataset

# --- 1. 설정 ---
PREPROCESSED_PATH = r"D:\workspace\nlp_project\preprocess\preprocess_text"
TRAIN_IMAGES_FOLDER = r"D:\workspace\nlp_project\data\Training\X_train"
VAL_IMAGES_FOLDER = r"D:\workspace\nlp_project\data\Validation\데이터_정리_validation\X_val"

VOCAB_PATH = os.path.join(PREPROCESSED_PATH, "vocab.pkl")
TRAIN_CAPTIONS_PATH = os.path.join(PREPROCESSED_PATH, "train_captions_padded.pkl")
TRAIN_FILENAMES_PATH = os.path.join(PREPROCESSED_PATH, "train_filenames.pkl")
VAL_CAPTIONS_PATH = os.path.join(PREPROCESSED_PATH, "val_captions_padded.pkl")
VAL_FILENAMES_PATH = os.path.join(PREPROCESSED_PATH, "val_filenames.pkl")

BATCH_SIZE = 16
EMBED_SIZE = 256
HIDDEN_SIZE = 256
NUM_LAYERS = 2
NUM_HEADS = 4
LEARNING_RATE = 4e-4
NUM_EPOCHS = 30

try:
    with open(VOCAB_PATH, 'rb') as f:
        vocab = pickle.load(f)
    VOCAB_SIZE = len(vocab)
    PAD_IDX = vocab['<pad>']
    print(f"단어 사전 로드 완료. 총 단어 수: {VOCAB_SIZE}")
except FileNotFoundError:
    print(f"오류: 단어 사전({VOCAB_PATH})을 찾을 수 없습니다.")
    sys.exit(1)


# --- 2. 모델 정의 ---

class EncoderCNN(nn.Module):
    def __init__(self, embed_size):
        super(EncoderCNN, self).__init__()
        resnet = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        modules = list(resnet.children())[:-1]
        self.resnet = nn.Sequential(*modules)
        self.fc = nn.Linear(resnet.fc.in_features, embed_size)
        self.bn = nn.BatchNorm1d(embed_size, momentum=0.01)

    def forward(self, images):
        with torch.no_grad():
            features = self.resnet(images)
        features = features.reshape(features.size(0), -1)
        features = self.fc(features)
        features = self.bn(features)
        return features

class DecoderTransformer(nn.Module):
    def __init__(self, embed_size, hidden_size, vocab_size, num_layers, num_heads, pad_idx):
        super(DecoderTransformer, self).__init__()
        self.embed_size = embed_size
        self.vocab_size = vocab_size
        self.pad_idx = pad_idx

        self.word_embedding = nn.Embedding(vocab_size, embed_size)
        self.positional_embedding = nn.Embedding(500, embed_size)
        
        decoder_layer = nn.TransformerDecoderLayer(
            d_model=embed_size,
            nhead=num_heads,
            dim_feedforward=hidden_size,
            batch_first=True 
        )
        self.transformer_decoder = nn.TransformerDecoder(decoder_layer, num_layers=num_layers)
        
        self.fc_out = nn.Linear(embed_size, vocab_size)
        self.dropout = nn.Dropout(0.3)

    def _generate_square_subsequent_mask(self, sz):
        mask = (torch.triu(torch.ones(sz, sz)) == 1).transpose(0, 1)
        mask = mask.float().masked_fill(mask == 0, float('-inf')).masked_fill(mask == 1, float(0.0))
        return mask

    def forward(self, features, captions):
        # [수정됨] 여기서는 captions를 자르지 않고 그대로 사용합니다.
        batch_size, seq_length = captions.shape
        
        positions = torch.arange(0, seq_length).expand(batch_size, seq_length).to(captions.device)
        captions_embed = self.word_embedding(captions) + self.positional_embedding(positions)
        captions_embed = self.dropout(captions_embed)
        
        features = features.unsqueeze(1) 
        
        caption_pad_mask = (captions == self.pad_idx)
        tgt_mask = self._generate_square_subsequent_mask(seq_length).to(captions.device)
        
        output = self.transformer_decoder(
            tgt=captions_embed,
            memory=features,
            tgt_mask=tgt_mask,
            tgt_key_padding_mask=caption_pad_mask
        )
        
        output = self.fc_out(output)
        return output

class ImageCaptionModel(nn.Module):
    def __init__(self, embed_size, hidden_size, vocab_size, num_layers, num_heads, pad_idx):
        super(ImageCaptionModel, self).__init__()
        self.encoder = EncoderCNN(embed_size)
        self.decoder = DecoderTransformer(embed_size, hidden_size, vocab_size, num_layers, num_heads, pad_idx)

    def forward(self, images, captions):
        features = self.encoder(images)
        outputs = self.decoder(features, captions)
        return outputs


# --- 3. 학습 및 평가 루프 ---

def train_epoch(model, train_loader, optimizer, criterion, device):
    model.train()
    total_loss = 0
    
    for idx, (images, captions) in enumerate(train_loader):
        images = images.to(device)
        captions = captions.to(device)
        
        # [수정됨] 입력과 정답 분리
        caption_input = captions[:, :-1] # <end> 제거 (입력)
        caption_target = captions[:, 1:] # <start> 제거 (정답)
        
        outputs = model(images, caption_input)
        
        loss = criterion(outputs.reshape(-1, VOCAB_SIZE), caption_target.reshape(-1))
        
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
        
        if (idx + 1) % 50 == 0:
            print(f'Batch [{idx+1}/{len(train_loader)}], Loss: {loss.item():.4f}')
            
    return total_loss / len(train_loader)

def evaluate(model, val_loader, criterion, device):
    model.eval()
    total_loss = 0
    
    with torch.no_grad():
        for images, captions in val_loader:
            images = images.to(device)
            captions = captions.to(device)
            
            # [수정됨] 입력과 정답 분리
            caption_input = captions[:, :-1]
            caption_target = captions[:, 1:]
            
            outputs = model(images, caption_input)
            loss = criterion(outputs.reshape(-1, VOCAB_SIZE), caption_target.reshape(-1))
            
            total_loss += loss.item()
            
    return total_loss / len(val_loader)


# --- 4. 메인 실행 ---
if __name__ == "__main__":
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"--- 장치 설정: {device} ---")

    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]
    
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean, std)
    ])
    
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
        
        train_loader = DataLoader(dataset=train_dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
        val_loader = DataLoader(dataset=val_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
        
        print(f"학습 데이터: {len(train_dataset)}개, 검증 데이터: {len(val_dataset)}개")
    except Exception as e:
        print(f"데이터 로딩 실패: {e}")
        sys.exit(1)

    print("\n--- 모델 초기화 ---")
    model = ImageCaptionModel(
        embed_size=EMBED_SIZE,
        hidden_size=HIDDEN_SIZE,
        vocab_size=VOCAB_SIZE,
        num_layers=NUM_LAYERS,
        num_heads=NUM_HEADS,
        pad_idx=PAD_IDX
    ).to(device)
    
    criterion = nn.CrossEntropyLoss(ignore_index=PAD_IDX)
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)

    print("\n--- 모델 학습 시작 ---")
    for epoch in range(1, NUM_EPOCHS + 1):
        print(f"\n--- Epoch {epoch}/{NUM_EPOCHS} ---")
        train_loss = train_epoch(model, train_loader, optimizer, criterion, device)
        val_loss = evaluate(model, val_loader, criterion, device)
        print(f"Epoch {epoch} 완료 | Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f}")

    model_save_path = os.path.join(PREPROCESSED_PATH, "caption_model.pth")
    torch.save(model.state_dict(), model_save_path)
    print(f"\n--- 학습 완료. 모델 저장: {model_save_path} ---")