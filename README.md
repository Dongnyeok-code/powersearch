# 📚 스마트 교내 문서 & 미디어 AI 검색기 Pro

초등학교 교사 및 학교 행정 업무를 지원하기 위한 **AI 기반 문서/미디어 스마트 검색 및 자동 분류 시스템**입니다.  
Gemini 2.5 Flash 모델과 RAG(검색 증강 생성) 파이프라인을 탑재하여 교내 HWP, PDF, 엑셀 표 데이터, 파워포인트, 미디어 파일의 위치와 내용을 초고속으로 파악하고 답변합니다.

---

## ✨ 핵심 기능

- 🔍 **다양한 파일 포맷 통합 파싱**
  - **문서**: HWP, HWPX, PDF, DOCX, PPTX, PPT, TXT, CSV
  - **엑셀(XLSX, XLS)**: `pandas`를 이용해 시트별 표(Table) 데이터를 마크다운 구조로 완벽 파싱
  - **미디어/압축파일**: MP4, MP3, JPG, PNG, ZIP 파일 위치 및 파일명 키워드 검색
- 🤖 **Self-Correction 기반 RAG 답변 시스템**
  - 연관도가 가장 높은 상위 5개 파일의 **전체 본문을 심층 분석**
  - AI 내부 자기 검토(Self-Correction) 프로세스를 거쳐 환각(Hallucination) 없이 정확한 출처(`[출처: 파일명]`) 표기
- ⚡ **스마트 캐싱 & 증분 색인 (Incremental Indexing)**
  - 처음 스캔한 파일의 본문과 벡터 임베딩을 `rag_index.json`에 저장
  - 재검색 시 디스크 파싱을 반복하지 않아 PC 자원 소모 및 API 토큰 사용량 극소화
- 🎨 **UI Pro Max 모던 디자인**
  - 글래스모피즘(Glassmorphism) 스타일 카드 레이아웃 적용
  - 교사 전용 퀵 질문 칩(Quick Prompts) 제공 및 답변 TXT 파일 저장 기능
- 🚚 **`sorter.py` 초고속 문서 자동 분류기**
  - 어지럽게 흩어진 교내 파일들을 고유 ID 매칭 및 원래 폴더 맥락(Context) 분석을 통해 카테고리별로 자동 정리
  - CPU 멀티프로세싱 병렬 파싱 지원

---

## 🛠️ 기술 스택 (Tech Stack)

- **Frontend / Framework**: Streamlit
- **AI Models**: Google Gemini 3.1 Flash-lite (`gemini-3.1-flash-lite`), Text Embedding 004 (`text-embedding-004`)
- **Language & Libraries**: Python 3.10+, Pandas, OpenPyXL, NumPy, Python-Dotenv
- **Document Parser**: `kordoc` (Node.js CLI) for HWP/PDF/Word parsing

---

## 📋 사전 준비 사항 (Prerequisites)

1. **Python 3.10** 이상 설치
2. **Node.js** 설치 (HWP 및 PDF 파싱 도구인 `npx kordoc` 실행용)
3. **Google Gemini API Key** 발급 ([Google AI Studio](https://aistudio.google.com/)에서 발급 가능)

---

## 🚀 설치 및 실행 방법

### 1. 리포지토리 클론 (Clone)
```bash
git clone [https://github.com/사용자이름/저장소이름.git](https://github.com/사용자이름/저장소이름.git)
cd 저장소이름
