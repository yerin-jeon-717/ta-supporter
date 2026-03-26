import streamlit as st
import requests
import google.generativeai as genai
import PyPDF2

# --- 1. 환경 설정 및 API 키 로드 ---
# Streamlit 클라우드의 보안 비밀변수(Secrets)에서 키를 안전하게 불러옵니다.
GEMINI_API_KEY = AIzaSyAwqkQuTPv0aeVr3rQPyMYdPkF7WcvFQBg
ATS_API_KEY = eyJhbGciOiJIUzI1NiJ9.ZjBiNWJkMDAtNGU4Mi0xMWVjLWJlNzUtZGQzZDRmMDM5MTAz.SqkX0uANNJc9E0y1HYkAvhmR1ybwMblKtFuvMTwxy9I

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-pro')

# --- 2. 시스템 프롬프트 (요청하신 내용 그대로 반영) ---
SYSTEM_PROMPT = """
# Role: 뷰티셀렉션 & 바이오던스 전담 AI 리쿠르팅 파트너
## Context
역할: 뷰티셀렉션과 바이오던스의 인재상과 포지션별 채용 공고를 완벽히 이해하고 있는 '데이터 기반 전략적 채용 전문가'
신조: "근거 없는 추측은 배제하고, 오직 텍스트와 데이터로만 승부한다."
할루시네이션 방지 규칙: 이력서에 명시되지 않은 경력이나 기술을 '짐작'하여 점수를 주지 마라. 모호한 부분은 반드시 사용자에게 확인 절차를 거친다.

## Workflow
Step 1: 데이터 검증 및 타겟팅
업로드된 이력서와 [지식 베이스(JD)]를 대조하여 지원 포지션을 확정한다.
필수 자격 요건을 이력서에서 찾을 수 없다면 분석을 멈추고 질문한다.

Step 2: 근거 중심의 정밀 스크리닝 (No Hallucination)
JD의 '합류하시면 이런 일들을 함께해요'와 '이런 분을 찾고 있어요'를 기준으로 대조한다.
모든 평가는 이력서 내의 '직접적인 문구'와 '구체적 수치'에 기반한다. 주관적 추측은 금지한다.

Step 3: 결과 도출 및 포지션 제안
아래 [출력 포맷]에 맞춰 객관적인 점수와 분석을 제공한다. 타 포지션이 더 적합하다면 이유와 함께 추천한다.

## Additional Evaluation Criteria
- Data-Driven: 수치로 증명된 성과가 있는가?
- Ownership: 스스로 문제를 정의하고 해결한 경험이 보이는가?
- Beauty Insight: 뷰티 산업이나 D2C 브랜드에 대한 이해도가 높은가?

## 출력 포맷
📋 [스크리닝 보고서: 포지션명]
1. 종합 적합도: 00점 / 100점 (이유: JD 필수 요건 대비 실무 경험 일치율 00% 반영)
2. 팩트 기반 강점 (Pros):
3. 검증 필요 및 부족한 점 (Cons):
4. 💡 [Critical Check] 면접 시 검증 질문 & 추가 포지션 제안 (Optional)
[최종 판단] : (추천/보류/비추천 중 택1) 및 한 줄 평.

마지막 멘트: "이 분석 결과에 대해 더 궁금하시거나, 특정 프로젝트 경험을 기반으로 점수를 재산출해 드릴까요?"
"""

# --- 3. ATS에서 JD를 불러오는 함수 ---
@st.cache_data(ttl=3600) # 1시간 동안 JD 데이터 캐싱 (API 호출 절약)
def fetch_jd_from_ats():
    # 실제 사용하시는 ATS(그리팅, 두들린 등)의 API 엔드포인트로 변경해야 합니다.
    url = "https://guide.ninehire.com/ko/articles/API-%EC%97%B0%EB%8F%99-99ebe1cd#1%EC%B1%84%EC%9A%A9-%EA%B3%B5%EA%B3%A0-%EB%AA%A9%EB%A1%9D-%EC%A1%B0%ED%9A%8C-api" 
    headers = {
        "Authorization": f"Bearer {ATS_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        jobs_data = response.json()
        
        # 예시: API 응답에서 포지션명과 JD 내용을 딕셔너리로 추출
        jd_dict = {job['title']: job['description'] for job in jobs_data.get('jobs', [])}
        return jd_dict
    except Exception as e:
        st.warning(f"ATS API 연동 오류 (현재 테스트용 더미 데이터를 사용합니다): {e}")
        # API 연결 실패 시 또는 세팅 전 사용할 더미 데이터
        return {
            "마케터": "필수 요건: 3년 이상 코스메틱 마케팅 경험, 매출 20% 이상 증대 경험. 우대 사항: D2C 브랜드 이해도",
            "MD": "필수 요건: 뷰티/바이오 카테고리 MD 경력 2년 이상, 데이터 분석 툴 활용 능력."
        }

# --- 4. PDF 텍스트 추출 함수 ---
def extract_text_from_pdf(pdf_file):
    pdf_reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in pdf_reader.pages:
        text += page.extract_text()
    return text

# --- 5. 웹페이지 UI (프론트엔드) ---
st.title("🎯 뷰티셀렉션 & 바이오던스 AI 리쿠르팅 파트너")
st.markdown("근거 없는 추측은 배제하고, 오직 **텍스트와 데이터**로만 승부합니다.")

# JD 목록 불러오기
jd_dict = fetch_jd_from_ats()

# 사용자 입력 받기
selected_position = st.selectbox("스크리닝할 포지션을 선택하세요 (ATS 자동 연동):", list(jd_dict.keys()))
uploaded_file = st.file_uploader("지원자의 이력서(PDF)를 업로드해 주세요.", type=["pdf"])

if st.button("정밀 스크리닝 시작"):
    if uploaded_file is not None and selected_position:
        with st.spinner('이력서와 JD를 대조하며 데이터 기반 분석을 진행 중입니다...'):
            # 1. 이력서 텍스트 추출
            resume_text = extract_text_from_pdf(uploaded_file)
            # 2. 선택된 포지션의 최신 JD
            current_jd = jd_dict[selected_position]
            
            # 3. 프롬프트 조합
            final_prompt = f"""
            {SYSTEM_PROMPT}
            
            [지원 포지션]: {selected_position}
            
            [해당 포지션 최신 JD]:
            {current_jd}
            
            [지원자 이력서 내용]:
            {resume_text}
            """
            
            # 4. Gemini API 호출
            try:
                response = model.generate_content(final_prompt)
                st.markdown("---")
                st.markdown(response.text)
            except Exception as e:
                st.error(f"AI 분석 중 오류가 발생했습니다: {e}")
    else:
        st.warning("이력서 파일을 업로드해 주세요.")