# 자료 탐색과 작성 규칙

1. README.md에서 목적, 실제 입력, 실행 앱과 실험 코드의 구분을 읽는다.
2. docs/PROJECT_RECORD.md에서 사용자가 확인한 개인 기여와 미확인 항목을 읽는다.
3. 앱 구현은 app/app.py와 app/inference.py, 공용 프롬프트·점자 변환·경로는 common/, 학습·전처리는 README의 파일별 역할에 따라 확인한다.
4. docs/PREPARATION.md에서 업로드 정리 중 변경한 범위를, docs/CHANGES.md에서 폴더 구조 정리 변경 내역을 확인한다.

문서와 코드 경로는 이 저장소 루트 기준이다. 파일명만으로 모델을 추정하지 않는다. relabel_blip2.py는 실제로 BLIP Large를 사용한다.

앱의 Gemini 호출, BLIP 라벨 생성, ResNet50–Transformer 학습을 하나의 런타임으로 합쳐 설명하지 않는다. 코드 존재를 학습 완료·성능 검증·실제 이용자 검증으로 바꾸지 않는다.

개인 프로젝트의 전 과정 담당은 사용자 진술로 확인했다. 각 코드 줄의 작성 방식이나 개발 보조 AI 사용, 기간·성능 수치·실험 순서는 추정하지 않는다.

화면의 유니코드 점자와 물리적인 점자 출력 장치 연동을 구분한다. JSON 본문 읽기를 OCR 구현으로 바꾸지 않는다.

데이터 작업·모델 다운로드·학습·유료 API 호출은 단순 읽기 검토 중 실행하지 않는다. data_prep/organize_files.py, data_prep/preprocess_text.py, data_prep/relabel_blip2.py, training/train.py 등은 import 시 파일 작업 또는 초기화를 수행할 수 있다.

API 키와 .env는 문서·로그·커밋에 넣지 않는다. 실행에 키가 필요하더라도 실제 값을 요청서나 README에 기록하지 않는다.
