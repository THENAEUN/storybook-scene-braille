# 새 GitHub 저장소에 올리기

권장 저장소 이름: `storybook-scene-braille`

이 묶음에는 GitHub 저장소 생성이나 업로드를 이미 수행한 결과가 들어 있는 것이 아니다.

## 1. GitHub에서 빈 저장소 만들기

GitHub의 New repository에서 다음을 설정한다.

- Owner: THENAEUN
- Repository name: storybook-scene-braille
- Description: 동화 삽화의 한국어 장면 묘사와 유니코드 점자를 제공하는 개인 프로젝트
- Visibility: 공개 준비가 되었다면 Public, 정리 중이면 Private
- README·.gitignore·License 자동 추가: 선택하지 않음. 이 묶음에 README와 .gitignore가 포함되어 있다.

Create repository로 빈 저장소를 만든다. 다른 이름을 사용하면 아래 origin 주소도 바꾼다.

## 2. VS Code에서 새 프로젝트 폴더 열기

압축을 푼 `storybook-scene-braille` 폴더를 별도 VS Code 창으로 연다. 기존 naeun_career 폴더 안에 복사하지 않는다. 새로 연 폴더에는 app/app.py와 README.md가 바로 보여야 한다.

## 3. VS Code 터미널에서 업로드

아래 명령은 방금 연 새 프로젝트 폴더에서만 실행한다.

```bash
(
  set -e
  test -f app/app.py
  test -f README.md
  if git rev-parse --show-toplevel >/dev/null 2>&1; then
    echo "이미 Git 저장소 안입니다. 새 프로젝트 폴더 위치를 먼저 확인하세요."
    exit 1
  fi
  git init -b main
  git add .
  git commit -m "Initial commit: storybook scene description and braille"
  git remote add origin https://github.com/THENAEUN/storybook-scene-braille.git
  git push -u origin main
)
```

인증 안내가 뜨면 GitHub에서 사용할 계정으로 인증한다. 이 문서나 명령어에 토큰을 직접 붙여 넣어 보관하지 않는다.

업로드가 완료되면 GitHub에서 README, app/app.py, .gitignore가 보이는지 확인한다. 파일만 올리는 단계에는 API 키가 필요하지 않다.

## 4. 경력 저장소와 연결

새 저장소를 만든 후 naeun_career의 `projects/multimodal-braille.md`에 저장소 주소를 추가한다. 해당 파일은 이 업로드 묶음에 포함되지 않는다.

```markdown
- 코드 저장소: [storybook-scene-braille](https://github.com/THENAEUN/storybook-scene-braille)
```

아직 만들지 않은 저장소가 존재하는 것으로 기록하지 말고, 생성·업로드 후 연결한다.
