import os
import subprocess
import json
import re
import platform
import hashlib
import numpy as np
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai

# ==========================================
# 1. 스트림릿 화면 및 환경 변수 설정
# ==========================================
st.set_page_config(
    page_title="스마트 교내 문서 AI 검색기 Pro",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 🎨 UI/UX Pro Max 커스텀 CSS 스타일링
PRO_MAX_CSS = """
<style>
    .stApp {
        background-color: #0f172a;
        color: #f8fafc;
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, system-ui, Roboto, sans-serif;
    }
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #6366f1 0%, #a855f7 50%, #ec4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        color: #94a3b8;
        font-size: 0.95rem;
        margin-bottom: 1.5rem;
    }
    [data-testid="stSidebar"] {
        background-color: #1e293b !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }
    .glass-card {
        background: rgba(30, 41, 59, 0.7);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 14px;
        padding: 1.2rem;
        margin-bottom: 0.8rem;
        transition: all 0.25s ease-in-out;
    }
    .glass-card:hover {
        transform: translateY(-2px);
        border-color: rgba(99, 102, 241, 0.4);
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.3);
    }
    .badge-sim {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        font-size: 0.75rem;
        font-weight: 700;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        display: inline-block;
        margin-bottom: 0.5rem;
    }
    .badge-file {
        background: rgba(99, 102, 241, 0.2);
        color: #818cf8;
        border: 1px solid rgba(99, 102, 241, 0.4);
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.15rem 0.5rem;
        border-radius: 6px;
    }
    .stButton>button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }
    .stChatInputContainer {
        border-radius: 16px !important;
        border: 1px solid rgba(99, 102, 241, 0.3) !important;
    }
</style>
"""
st.markdown(PRO_MAX_CSS, unsafe_allow_html=True)

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    st.error("❌ `.env` 파일에서 GEMINI_API_KEY를 찾을 수 없습니다.")
    st.info("프로젝트 폴더 내 `.env` 파일에 `GEMINI_API_KEY=발급받은키`를 설정해 주세요.")
    st.stop()

DEFAULT_TARGET_DIR = "./documents"
EMBED_MODEL = "text-embedding-004"
LLM_MODEL = "gemini-3.1-flash-lite"

client = genai.Client(api_key=GEMINI_API_KEY)

TEXT_DOC_EXTS = ('.hwp', '.hwpx', '.pdf', '.docx', '.pptx', '.ppt', '.txt', '.csv')
EXCEL_EXTS = ('.xlsx', '.xls')
ALL_TEXT_EXTS = TEXT_DOC_EXTS + EXCEL_EXTS

MEDIA_EXTS = (
    '.mp4', '.avi', '.mkv', '.mov', '.wmv',
    '.mp3', '.wav', '.flac',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp',
    '.zip', '.rar', '.7z'
)

ALL_SUPPORTED_EXTS = ALL_TEXT_EXTS + MEDIA_EXTS

EXCLUDE_DIRS = {
    'windows', 'program files', 'program files (x86)', 'appdata', 
    '$recycle.bin', 'system volume information', '.git', 'node_modules', 
    '__pycache__', 'venv', '.venv'
}

# ==========================================
# 2. 핵심 유틸리티 함수
# ==========================================
def get_index_filename(target_dir: str) -> str:
    abs_path = os.path.abspath(target_dir)
    path_hash = hashlib.md5(abs_path.encode('utf-8')).hexdigest()[:8]
    return f"./rag_index_{path_hash}.json"

def parse_excel(file_path: str) -> str:
    try:
        excel_file = pd.read_excel(file_path, sheet_name=None)
        parsed_text = []
        for sheet_name, df in excel_file.items():
            if df.empty:
                continue
            df = df.fillna("")
            parsed_text.append(f"\n\n### [엑셀 시트: {sheet_name}]\n")
            # tabulate 미설치 시 예외 방지 Fallback
            try:
                parsed_text.append(df.to_markdown(index=False))
            except Exception:
                parsed_text.append(df.to_string(index=False))
        return "".join(parsed_text)
    except Exception:
        return ""

def parse_with_kordoc(file_path: str) -> str:
    try:
        res = subprocess.run(
            ["npx", "-y", "kordoc", os.path.abspath(file_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30
        )
        return res.stdout if res.returncode == 0 else ""
    except Exception:
        return ""

def parse_document(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    if ext in EXCEL_EXTS:
        return parse_excel(file_path)
    elif ext in ('.txt', '.csv'):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()
        except Exception:
            return ""
    elif ext in TEXT_DOC_EXTS:
        return parse_with_kordoc(file_path)
    return ""

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list:
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks

def get_embedding(text: str) -> list:
    try:
        response = client.models.embed_content(
            model=EMBED_MODEL,
            contents=text[:2000]
        )
        return response.embedding.values
    except Exception:
        return []

def cosine_similarity(a, b):
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))

def open_local_file(abs_file_path: str):
    if os.path.exists(abs_file_path):
        system_name = platform.system()
        if system_name == "Windows":
            os.startfile(abs_file_path)
        elif system_name == "Darwin":
            subprocess.run(["open", abs_file_path])
        else:
            subprocess.run(["xdg-open", abs_file_path])
        st.toast(f"🚀 파일 실행: {os.path.basename(abs_file_path)}")
    else:
        st.error("❌ 파일을 찾을 수 없습니다.")

# ==========================================
# 3. 스마트 증분 색인
# ==========================================
def sync_index(search_root_dir: str):
    index_file = get_index_filename(search_root_dir)
    index_data = {}
    
    if os.path.exists(index_file):
        try:
            with open(index_file, "r", encoding="utf-8") as f:
                index_data = json.load(f)
        except Exception:
            index_data = {}

    current_files = {}
    st.toast("🔍 스마트 파일 색인을 동기화하고 있습니다...")

    for root, dirs, files in os.walk(search_root_dir):
        dirs[:] = [d for d in dirs if d.lower() not in EXCLUDE_DIRS and not d.startswith('.')]
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in ALL_SUPPORTED_EXTS:
                full_path = os.path.abspath(os.path.join(root, f))
                try:
                    mtime = os.path.getmtime(full_path)
                    current_files[full_path] = mtime
                except Exception:
                    continue

    deleted_keys = [k for k in index_data.keys() if k not in current_files]
    for k in deleted_keys:
        del index_data[k]

    file_items = list(current_files.items())
    if file_items:
        progress_bar = st.progress(0, text="파일 탐색 및 캐싱 진행 중...")
        updated = False

        for idx, (full_path, mtime) in enumerate(file_items):
            progress_bar.progress((idx + 1) / len(file_items), text=f"스캔 ({idx+1}/{len(file_items)}): {os.path.basename(full_path)}")

            if full_path in index_data and index_data[full_path].get("mtime") == mtime:
                continue

            filename = os.path.basename(full_path)
            ext = os.path.splitext(filename)[1].lower()
            rel_from_root = os.path.relpath(full_path, search_root_dir)
            category = rel_from_root.split(os.sep)[0] if os.sep in rel_from_root else "기타"

            chunk_objects = []
            full_text = ""
            has_text_summary = False

            if ext in ALL_TEXT_EXTS:
                full_text = parse_document(full_path)
                if full_text.strip():
                    has_text_summary = True
                    chunks = chunk_text(full_text)
                    for c_idx, chunk_str in enumerate(chunks):
                        vec = get_embedding(chunk_str)
                        if vec:
                            chunk_objects.append({
                                "chunk_id": c_idx,
                                "content": chunk_str,
                                "vector": vec
                            })

            index_data[full_path] = {
                "mtime": mtime,
                "filename": filename,
                "rel_path": rel_from_root,
                "category": category,
                "ext": ext,
                "has_text_summary": has_text_summary,
                "full_text": full_text,
                "chunks": chunk_objects
            }
            updated = True

        progress_bar.empty()

        if updated or deleted_keys:
            with open(index_file, "w", encoding="utf-8") as f:
                json.dump(index_data, f, ensure_ascii=False, indent=2)

    return index_data

# ==========================================
# 4. 연관 파일 검색 (문서 + 미디어/일반 파일)
# ==========================================
def get_top_5_files(query: str, index_data: dict, selected_category: str):
    query_vec = get_embedding(query)
    file_scores = {}
    query_kws = [kw.lower() for kw in re.findall(r'\w+', query) if len(kw) > 1]

    for abs_path, file_info in index_data.items():
        if selected_category != "전체" and file_info.get("category") != selected_category:
            continue
        
        max_sim = 0.0
        for chunk in file_info.get("chunks", []):
            if query_vec:
                sim = cosine_similarity(query_vec, chunk["vector"])
                if sim > max_sim:
                    max_sim = sim

        filename_lower = file_info.get("filename", "").lower()
        if any(kw in filename_lower for kw in query_kws):
            max_sim += 0.35

        # 텍스트 문서 및 파일명 매칭 파일 포함 (미디어/압축파일도 검색 지원)
        if max_sim > 0.05 or any(kw in filename_lower for kw in query_kws):
            file_scores[abs_path] = {
                "sim": max_sim,
                "abs_path": abs_path,
                "filename": file_info.get("filename"),
                "rel_path": file_info.get("rel_path"),
                "has_text_summary": file_info.get("has_text_summary", False),
                "full_text": file_info.get("full_text", "")
            }

    sorted_files = sorted(file_scores.values(), key=lambda x: x["sim"], reverse=True)
    return sorted_files[:5]

def generate_self_corrected_answer(query: str, top_files: list, chat_history: list):
    # 텍스트 분석이 가능한 문서들만 파싱 컨텍스트로 전달
    text_files = [f for f in top_files if f.get("has_text_summary")]
    
    context_str = ""
    for idx, f in enumerate(text_files, 1):
        context_str += f"\n\n=== [참고 파일 {idx}: {f['filename']} (경로: {f['rel_path']}) ===\n{f['full_text']}\n"

    history_str = ""
    for msg in chat_history[-6:]:
        role_label = "사용자" if msg["role"] == "user" else "AI"
        history_str += f"{role_label}: {msg['content']}\n"

    system_prompt = """
    너는 초등학교 교사를 지원하는 최고 수준의 행정/교육 AI 어시스턴트야.
    사용자의 질문에 대해 아래 [엄격한 업무 지침]과 [Self-Correction 검토 프로세스]를 거쳐 답변을 산출해줘.

    [엄격한 업무 지침]
    1. 상위 연관 파일의 '전체 내용'을 심층 분석하여 정확한 팩트 기반으로 답변할 것.
    2. 답변 문장 끝에는 반드시 정확한 출처([출처: 파일명])를 표기할 것.
    3. 문서에 없는 내용은 절대 임의로 지어내지 말 것.

    [Self-Correction 검토 프로세스 (내부 수행 후 최종 결과만 출력)]
    - 초안 작성 후 검토: "제공된 파일의 전체 내용에 비추어 볼 때, 사용자의 질문에 완벽하고 정확하게 부합하는가?"
    - 오류 검사: 빠진 내용이나 잘못 해석된 수치/정보가 있다면 즉시 수정할 것.
    """

    user_prompt = f"""
    [대화 맥락 내역]
    {history_str if history_str else "없음 (새로운 대화 시작)"}

    [상위 연관 파일 전체 내용]
    {context_str if context_str else "본문 분석 가능한 관련 문서 없음 (파일명 일치 항목만 존재)"}

    [사용자 현재 질문]
    {query}
    """

    try:
        response = client.models.generate_content(
            model=LLM_MODEL,
            contents=[system_prompt, user_prompt]
        )
        return response.text
    except Exception as e:
        return f"답변 생성 중 오류가 발생했습니다: {e}"

# ==========================================
# 5. 스트림릿 UI 메인 구성
# ==========================================
def main():
    st.markdown('<div class="main-title">📚 교내 문서 & 미디어 AI 검색기 Pro</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Gemini 3.1 Flash-lite 기반 Self-Correction RAG 파이프라인 탑재</div>', unsafe_allow_html=True)

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "active_files" not in st.session_state:
        st.session_state.active_files = []
    if "last_target_dir" not in st.session_state:
        st.session_state.last_target_dir = ""

    # 사이드바
    with st.sidebar:
        st.markdown("### ⚙️ 제어판 및 설정")

        search_scope = st.radio(
            "📌 탐색 범위를 선택하세요",
            ["📁 기본 문서 폴더 (`./documents`)", "💻 컴퓨터 전체 / 사용자 지정 경로"],
            index=0
        )

        if "기본 문서 폴더" in search_scope:
            target_dir = os.path.abspath(DEFAULT_TARGET_DIR)
            os.makedirs(target_dir, exist_ok=True)
            st.caption(f"📍 현재 경로: `{target_dir}`")
        else:
            custom_path = st.text_input(
                "최상위 경로 입력",
                value="C:\\" if platform.system() == "Windows" else "/",
                help="드라이브 전체(C:\\)나 특정 대형 폴더 경로"
            )
            target_dir = os.path.abspath(custom_path)

        # 경로 변경 감지 시 자동 색인 동기화
        path_changed = (st.session_state.last_target_dir != target_dir)
        if path_changed or "index_data" not in st.session_state or st.sidebar.button("🔄 파일 스캔 및 색인 새로고침", use_container_width=True):
            st.session_state["index_data"] = sync_index(target_dir)
            st.session_state.last_target_dir = target_dir

        index_data = st.session_state["index_data"]

        categories = ["전체"] + sorted(list(set(info.get("category", "기타") for info in index_data.values())))
        selected_category = st.selectbox("📂 카테고리 필터링", categories)

        st.divider()

        if st.button("🧹 대화 맥락 초기화", type="primary", use_container_width=True):
            st.session_state.messages = []
            st.session_state.active_files = []
            st.toast("대화 기록이 깔끔하게 초기화되었습니다.")
            st.rerun()

        if st.button("🗑️ 색인 파일 완전 삭제", use_container_width=True):
            idx_file = get_index_filename(target_dir)
            if os.path.exists(idx_file):
                os.remove(idx_file)
            st.session_state["index_data"] = {}
            st.session_state.messages = []
            st.session_state.active_files = []
            st.rerun()

        st.divider()
        st.metric("현재 색인된 총 파일 수", f"{len(index_data)} 개")

    # 💡 퀵 질문 칩 (신규 제안 기능 3)
    st.caption("💡 자주 쓰는 퀵 질문:")
    q_cols = st.columns(4)
    quick_query = None
    if q_cols[0].button("📝 5학년 평가계획 요약", use_container_width=True):
        quick_query = "5학년 평가계획 내용을 요약해줘"
    if q_cols[1].button("📂 학급운영 서식 찾아줘", use_container_width=True):
        quick_query = "학급운영이나 학생지도 관련 문서나 서식을 찾아줘"
    if q_cols[2].button("📊 체험학습 관련 자료", use_container_width=True):
        quick_query = "현장체험학습 관련 문서나 사진 파일을 검색해줘"
    if q_cols[3].button("🎥 교내 행사 영상/사진", use_container_width=True):
        quick_query = "입학식, 졸업식 등 행사 영상이나 사진 파일 위치 알려줘"

    # 대화 기록 출력
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 채팅 입력 처리
    input_query = st.chat_input("질문이나 검색어를 입력하세요 (예: 5학년 8단원 평가계획 알려줘)")
    query = quick_query or input_query

    if query:
        st.session_state.messages.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.markdown(query)

        with st.chat_message("assistant"):
            with st.spinner("🤖 상위 연관 문서를 정밀 파싱하고 Self-Correction 검토 중입니다..."):
                top_5_files = get_top_5_files(query, index_data, selected_category)
                
                if top_5_files:
                    st.session_state.active_files = top_5_files
                elif not st.session_state.active_files:
                    st.session_state.active_files = []

                answer = generate_self_corrected_answer(
                    query, 
                    st.session_state.active_files, 
                    st.session_state.messages
                )

                st.markdown(answer)

                # 📥 신규 제안 기능 1: AI 답변 파일 다운로드 버튼
                st.download_button(
                    label="📥 답변 텍스트 파일 저장 (.txt)",
                    data=answer,
                    file_name=f"AI_답변_{query[:10]}.txt",
                    mime="text/plain"
                )

                # 연관 파일 카드 뷰
                if st.session_state.active_files:
                    st.markdown("---")
                    st.markdown("#### 📄 연관성 높은 상위 분석 파일")
                    cols = st.columns(min(len(st.session_state.active_files), 5))
                    
                    for idx, file_item in enumerate(st.session_state.active_files):
                        with cols[idx]:
                            ext_label = file_item['filename'].split('.')[-1].upper() if '.' in file_item['filename'] else 'FILE'
                            st.markdown(f"""
                            <div class="glass-card">
                                <span class="badge-sim">{file_item['sim']*100:.0f}% 일치</span><br/>
                                <span class="badge-file">{ext_label}</span>
                                <p style="font-weight:700; font-size:0.88rem; margin-top:0.4rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="{file_item['filename']}">
                                    {file_item['filename']}
                                </p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            if st.button("🚀 열기", key=f"chat_open_{idx}_{query[:5]}", use_container_width=True):
                                open_local_file(file_item["abs_path"])

                    # 🔍 신규 제안 기능 2: 참고 본문 미리보기 아코디언
                    with st.expander("📖 분석된 상위 문서 전체 본문 미리보기"):
                        for f_item in st.session_state.active_files:
                            if f_item.get("has_text_summary"):
                                st.markdown(f"**📄 {f_item['filename']}**")
                                st.text_area("본문 내용", f_item["full_text"], height=150, key=f"preview_full_{f_item['filename']}")

        st.session_state.messages.append({"role": "assistant", "content": answer})

if __name__ == "__main__":
    main()
