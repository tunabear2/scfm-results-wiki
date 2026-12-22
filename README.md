# 장기이식 예후 예측 연구(single-cell Foundation Model)

작업 타이틀 ↔ 결과 figure 를 짝지어 찾아보는 개인 위키 (MkDocs Material).
원본 자료는 `/home/tunabear2/DW` 에 있고, 여기에는 목록(catalog)과 웹용으로 줄인 그림 사본만 둔다.

## 구조
- `catalog/*.yaml` — 작업 1건 = 파일 1개. 형식은 `catalog/_SCHEMA.md`. **고치는 곳은 여기뿐.**
- `catalog/_parked/` — 빼 둔 예전 항목 (사이트에 나오지 않음)
- `modality/*.yaml` — 모달리티(Microarray · Bulk · Single-cell) 페이지 정의. 단계와 DW 코드 경로를 적으면 빌드가 코드 파일을 읽어 싣는다.
- `pages/<theme>/*.yaml` — 주제 탭 안의 코드 페이지 정의(형식은 modality 와 같음). `part: embed|finetune` 을 주면 `fm/<모델>.py` 에서 그 서브커맨드가 부르는 부분만 발췌한다. 코드는 주석을 지우고 싣는다.
- 큰 목차는 3개: FM 구현 / 장기 이식 거부반응 classifier test / 장기 이식 생존 예측 테스트 (사용자가 선별한 내용만 싣는다)
- `실시간 코드 체크` 탭(`pages/livecode/`) — 지금 돌리는 작업의 코드를 선별 없이 올려 확인하는 곳. 새로 올리는 코드는 여기에 둔다.
- `notes/paper/*.md`, `notes/references/*.md` — 논문 작업 · 참고 문헌 탭. 손으로 쓰는 마크다운이고 빌드가 `docs/` 로 그대로 옮긴다. 파일을 추가하면 목차에 자동으로 들어간다(제목 = 첫 `#` 줄).
- `build_site.py` — catalog → `docs/` + `mkdocs.yml` 생성 (둘 다 생성물, 직접 수정 금지)
- `theme/` — 사이트 설정 원본(`mkdocs.base.yml`)과 스타일(`extra.css`)

## 쓰는 법
```bash
.venv/bin/python build_site.py     # catalog 반영
.venv/bin/mkdocs serve -a 0.0.0.0:8000   # 미리보기 (ssh -L 8000:localhost:8000 로 접속)
.venv/bin/mkdocs gh-deploy --force      # https://tunabear2.github.io/scfm-results-wiki/ 에 게시
```

## 새 작업 추가
1. `catalog/<날짜>-<slug>.yaml` 작성 (제목, 질문, 핵심 결과, 대표 figure 경로+캡션)
2. `build_site.py` 재실행
