import streamlit as st
import requests
from bs4 import BeautifulSoup
import sqlite3
import pandas as pd
from datetime import datetime
from fpdf import FPDF
import plotly.express as px

# --- 1. PDF 클래스 ---
class AccessibilityPDF(FPDF):
    def __init__(self):
        super().__init__()
        try:
            self.add_font('Nanum', '', 'NanumGothic.ttf', uni=True)
        except:
            pass

    def header(self):
        self.set_fill_color(252, 250, 242)
        self.rect(0, 0, 210, 297, 'F')
        self.set_fill_color(30, 58, 138) 
        self.rect(0, 0, 210, 30, 'F') 
        self.set_text_color(255, 255, 255)
        try:
            self.set_font('Nanum', '', 16)
        except:
            self.set_font('Arial', 'B', 16)
        self.set_xy(0, 10)
        self.cell(0, 10, 'WEB ACCESSIBILITY DIAGNOSTIC REPORT', 0, 1, 'C')
        self.set_fill_color(234, 179, 8) 
        self.rect(0, 30, 210, 1.5, 'F')
        self.ln(20)

    def chapter_title(self, title):
        try:
            self.set_font('Nanum', '', 12)
        except:
            self.set_font('Arial', 'B', 12)
        self.set_fill_color(230, 230, 230)
        self.cell(0, 10, title, 0, 1, 'L', 1)
        self.ln(4)

    def chapter_body(self, body):
        try:
            self.set_font('Nanum', '', 10)
        except:
            self.set_font('Arial', '', 10)
        self.set_text_color(51, 51, 51)
        self.multi_cell(0, 8, body)
        self.ln()

# --- 2. 분석 엔진 ---
def analyze_accessibility(url):
    try:
        response = requests.get(url, timeout=5)
        soup = BeautifulSoup(response.text, 'html.parser')
        imgs = soup.find_all('img')
        bad_images = [img.get('src') for img in imgs if not img.get('alt') or img.get('alt').strip() == ""]        
        headings = [int(tag.name[1]) for tag in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])]
        h_issues_count = 0
        for i in range(len(headings) - 1):
            if headings[i+1] - headings[i] > 1:
                h_issues_count += 1
        links = soup.find_all('a')
        l_issues = len([a.text.strip() for a in links if a.text.strip() in ["더보기", "클릭", "여기를 클릭", "more"]])
        inputs = [i for i in soup.find_all('input') if i.get('type') not in ['hidden', 'submit', 'button', 'reset']]        
        i_issues = 0 
        for i in inputs:
            if not i.get('id') or not soup.find('label', attrs={'for': i.get('id')}):
                i_issues += 1
        html_tag = soup.find('html')
        lang_issue = 1 if not html_tag or not html_tag.get('lang') else 0
        deduction = (len(bad_images)*5) + (h_issues_count * 10) + (l_issues * 5) + (i_issues * 5) + (lang_issue * 20)        
        score = max(0, 100 - deduction)
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return score, len(bad_images), h_issues_count, l_issues, i_issues, lang_issue, date_str, bad_images
    except Exception as e:
        st.error(f"분석 중 오류 발생: {e}")
        return None

import streamlit_authenticator as stauth

# --- 2.5 로그인 설정 (임시) ---
# 실제 배포 시에는 이 정보를 별도의 비밀 설정(Secrets)으로 옮길 겁니다.
names = ["Admin User"]
usernames = ["admin"]
passwords = ["1234"]  # 나중에 해싱(암호화) 처리가 필요합니다.

# 비밀번호 암호화 (로그인 도구가 인식할 수 있게)
hashed_passwords = stauth.Hasher(passwords).generate()

authenticator = stauth.Authenticate(
    names, usernames, hashed_passwords,
    "accessibility_cookie", "signature_key", cookie_expiry_days=30
)

# 로그인 화면 출력
name, authentication_status, username = authenticator.login("Login", "main")

if authentication_status == False:
    st.error("사용자 이름 또는 비밀번호가 틀립니다.")
    st.stop() # 인증 실패 시 아래 코드를 실행하지 않음
elif authentication_status == None:
    st.warning("로그인이 필요합니다.")
    st.stop() # 로그인 전에는 아무것도 안 보여줌

# --- 여기서부터 기존 '4. 메인 UI' 코드가 이어집니다 ---
if authentication_status:
    authenticator.logout("Logout", "sidebar") # 사이드바에 로그아웃 버튼 추가
    # ... 기존 메뉴 로직 ...

# --- 3. 데이터베이스 설정 ---
st.set_page_config(page_title="Accessibility Master", page_icon="🛡️", layout="wide")
conn = sqlite3.connect('accessibility.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS reports
             (id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT, score INTEGER, 
              m_alt INTEGER, h_iss INTEGER, l_iss INTEGER, i_iss INTEGER, lang_iss INTEGER, date TEXT)''')
conn.commit()


# --- 4. 메인 UI ---
st.sidebar.title("🛠️ 메뉴")
# 대시보드 이름을 '📈 평가 대시보드'로 통일
menu = st.sidebar.radio("메뉴 선택", ["🎯 실시간 진단", "📊 히스토리 & 리포트", "📈 평가 대시보드", "📚 KWCAG란?", "💡 웹 접근성의 중요성"])

st.sidebar.markdown("""
    <hr>
    <div style="text-align: center;">
        <h2 style="color: #1E3A8A;">🛡️ Master Guard</h2>
        <p style="font-size: 12px;">Web Accessibility Auditor</p>
    </div>
""", unsafe_allow_html=True)

# 4-1. 실시간 진단 페이지
if menu == "🎯 실시간 진단":
    st.title("🔍 실시간 웹 접근성 진단")
    url = st.text_input("사이트 주소를 입력하세요", "https://")
    if st.button("진단 시작"):
        res = analyze_accessibility(url)
        if res:
            score, m_alt, h_iss, l_iss, i_iss, lang_iss, date, bad_images_list = res
            c.execute("INSERT INTO reports (url, score, m_alt, h_iss, l_iss, i_iss, lang_iss, date) VALUES (?,?,?,?,?,?,?,?)",
                      (url, score, m_alt, h_iss, l_iss, i_iss, lang_iss, date))
            conn.commit()
            st.balloons()
            st.write(f"### 종합 진단 결과 : {score}점")
            st.progress(score/100)
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("최종 점수", f"{score}점")
            col2.metric("이미지 누락", f"{m_alt}건")
            col3.metric("제목 오류", f"{h_iss}건")
            col4.metric("기타 오류", f"{l_iss + i_iss + lang_iss}건")
            if m_alt > 0:
                with st.expander("🚨 대체 텍스트가 누락된 이미지 확인"):
                    for img_url in bad_images_list:
                        full_url = img_url if img_url.startswith('http') else url.rstrip('/') + '/' + img_url.lstrip('/')
                        st.image(full_url, width=300)
                        st.code(f'<img src="{img_url}" alt="...">')

# 4-2. 히스토리 페이지
elif menu == "📊 히스토리 & 리포트":
    st.title("📊 분석 이력 및 상세 리포트")
    df = pd.read_sql_query("SELECT * FROM reports ORDER BY id DESC", conn)
    if not df.empty:
        selected_id = st.selectbox("리포트 선택", options=df['id'], 
                                   format_func=lambda x: f"[{df[df['id']==x]['date'].values[0]}] {df[df['id']==x]['url'].values[0]}")
        record = df[df['id'] == selected_id].iloc[0]
        if st.button("📄 상세 PDF 리포트 생성"):
            pdf = AccessibilityPDF()
            pdf.add_page()
            pdf.chapter_title("Diagnosis Overview")
            pdf.chapter_body(f"URL: {record['url']}\nDate: {record['date']}\nScore: {record['score']}")
            pdf_out = pdf.output(dest='S')
            st.download_button("📥 PDF 다운로드", data=bytes(pdf_out), file_name="Report.pdf", mime="application/pdf")
    else:
        st.write("기록이 없습니다.")

# 4-3. 평가 대시보드 (수정됨)
elif menu == "📈 평가 대시보드":
    st.title("📈 웹 접근성 통합 대시보드")
    df_all = pd.read_sql_query("SELECT * FROM reports", conn)
    if not df_all.empty:
        st.sidebar.subheader("🎯 필터")
        url_list = ["전체 보기"] + sorted(df_all['url'].unique().tolist())
        target_url = st.sidebar.selectbox("사이트 선택", url_list)
        df_display = df_all if target_url == "전체 보기" else df_all[df_all['url'] == target_url]
        df_display['date'] = pd.to_datetime(df_display['date'])
        
        m1, m2, m3 = st.columns(3)
        m1.metric("진단 횟수", f"{len(df_display)}건")
        m2.metric("평균 점수", f"{df_display['score'].mean():.1f}점")
        m3.metric("최근 점수", f"{df_display.iloc[-1]['score']}점")
        
        c1, c2 = st.columns(2)
        with c1:
            fig = px.area(df_display, x="date", y="score", title="점수 변화 히스토리")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            err_data = pd.DataFrame({
                '유형': ['이미지', '제목', '링크', '레이블', '언어'],
                '개수': [df_display['m_alt'].sum(), df_display['h_iss'].sum(), 
                         df_display['l_iss'].sum(), df_display['i_iss'].sum(), df_display['lang_iss'].sum()]
            })
            st.bar_chart(data=err_data, x='유형', y='개수')
    else:
        st.info("진단 데이터가 없습니다.")

# 4-4. KWCAG란? (보충됨)
elif menu == "📚 KWCAG란?":
    st.title("📚 KWCAG 2.2 가이드라인")
    st.info("한국형 웹 콘텐츠 접근성 지침(Korean Web Content Accessibility Guidelines)은 모든 사용자가 정보에 평등하게 접근하도록 보장하는 국가 표준입니다.")
    
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("💡 4대 원칙")
        st.markdown("""
        1. **인식의 용이성**: 모든 콘텐츠는 사용자가 인식할 수 있어야 함.
        2. **운용의 용이성**: 사용자 인터페이스 구성 요소는 운용 가능해야 함.
        3. **이해의 용이성**: 콘텐츠는 이해할 수 있어야 함.
        4. **견고성**: 미래의 기술로도 접근 가능하도록 견고해야 함.
        """)
    with col_b:
        st.subheader("🔍 주요 검사 항목")
        data = {
            "항목": ["대체 텍스트", "제목 구조", "명도 대비", "키보드 접근성"],
            "핵심 내용": ["이미지에 설명 제공", "H1~H6 논리적 순서", "4.5:1 이상의 대비", "마우스 없이 사용 가능"]
        }
        st.table(pd.DataFrame(data))

# 4-5. 중요성 (보충됨)
elif menu == "💡 웹 접근성의 중요성":
    st.title("💡 왜 웹 접근성을 지켜야 할까요?")
    
    st.success("### 1. 법적 준수 (Legal Compliance)")
    st.write("'장애인차별금지법'에 의해 공공기관 및 대다수의 법인은 웹 접근성 준수가 의무화되어 있습니다.")
    
    st.warning("### 2. 사용자 층 확대 (Expanding Audience)")
    st.write("고령자, 시각/청각 장애인뿐만 아니라 일시적 부상자나 모바일 환경 사용자 모두에게 더 나은 경험을 제공합니다.")
    
    st.info("### 3. 검색 엔진 최적화 (SEO)")
    st.write("대체 텍스트와 올바른 제목 구조는 검색 로봇이 페이지를 더 정확하게 읽도록 도와 노출 순위를 높여줍니다.")