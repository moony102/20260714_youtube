import streamlit as st
import os
import re
import requests
import pandas as pd
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from googleapiclient.discovery import build

# 페이지 기본 설정
st.set_page_config(page_title="유튜브 댓글 워드클라우드", page_icon="☁️", layout="wide")

# ---------------------------------------------------------
# 1. 한글 폰트 자동 다운로드 설정 (스트림릿 클라우드 한글 깨짐 방지)
# ---------------------------------------------------------
@st.cache_resource
def get_font_path():
    font_path = "NanumGothic.ttf"
    if not os.path.exists(font_path):
        url = "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Regular.ttf"
        response = requests.get(url, allow_redirects=True)
        with open(font_path, 'wb') as f:
            f.write(response.content)
    return font_path

font_path = get_font_path()

# ---------------------------------------------------------
# 2. 유튜브 API 설정 및 데이터 수집 함수
# ---------------------------------------------------------
def get_youtube_comments(video_url, max_results=100):
    # 환경 변수 또는 Streamlit Secrets에서 API 키 가져오기
    api_key = os.environ.get("YOUTUBE_API_KEY") or st.secrets.get("YOUTUBE_API_KEY")
    
    if not api_key:
        st.error("API 키를 찾을 수 없습니다. YOUTUBE_API_KEY 환경변수를 확인해주세요.")
        return []

    # URL에서 비디오 ID 추출
    video_id_match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", video_url)
    if not video_id_match:
        st.error("유효한 유튜브 영상 링크가 아닙니다.")
        return []
    
    video_id = video_id_match.group(1)
    youtube = build('youtube', 'v3', developerKey=api_key)
    comments = []

    try:
        # 댓글 가져오기 (최상위 댓글만)
        request = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=max_results,
            textFormat="plainText"
        )
        response = request.execute()

        for item in response.get('items', []):
            comment = item['snippet']['topLevelComment']['snippet']['textDisplay']
            comments.append(comment)

        return comments
    except Exception as e:
        st.error(f"댓글을 가져오는 중 오류가 발생했습니다: {e}")
        return []

# ---------------------------------------------------------
# 3. 텍스트 정제 및 워드클라우드 생성 함수
# ---------------------------------------------------------
def clean_text(text_list):
    text = " ".join(text_list)
    # 특수문자 및 자음/모음 단독 사용 제거 (ㅋㅋㅋ, ㅎㅎㅎ 등 유지하고 싶다면 수정 가능)
    text = re.sub(r'[^가-힣a-zA-Z0-9\s]', ' ', text)
    return text

def generate_wordcloud(text):
    wc = WordCloud(
        font_path=font_path,
        width=800, 
        height=400, 
        background_color='white',
        colormap='Set2', # 멋진 색상 테마 적용
        max_words=150,
        prefer_horizontal=0.9
    ).generate(text)
    
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.imshow(wc, interpolation='bilinear')
    ax.axis('off')
    return fig

# ---------------------------------------------------------
# 4. 스트림릿 UI 구성
# ---------------------------------------------------------
st.title("☁️ 유튜브 댓글 워드클라우드 분석기")
st.markdown("유튜브 영상의 링크를 입력하면 시청자들의 댓글을 분석하여 핵심 키워드를 시각화합니다.")

# 사용자 입력
video_url = st.text_input("유튜브 영상 링크(URL)를 입력하세요:", placeholder="https://www.youtube.com/watch?v=...")
col1, col2 = st.columns([1, 4])
with col1:
    comment_count = st.number_input("수집할 댓글 수", min_value=10, max_value=500, value=100, step=10)

if st.button("댓글 분석 시작", type="primary"):
    if video_url:
        with st.spinner('댓글을 수집하고 분석하는 중입니다...'):
            # 댓글 수집
            comments = get_youtube_comments(video_url, max_results=comment_count)
            
            if comments:
                st.success(f"성공적으로 {len(comments)}개의 댓글을 수집했습니다!")
                
                # 텍스트 처리
                cleaned_text = clean_text(comments)
                
                # 결과 출력 레이아웃 분리
                tab1, tab2 = st.tabs(["🎨 워드클라우드", "📝 원본 댓글 데이터"])
                
                with tab1:
                    st.subheader("댓글 핵심 키워드 시각화")
                    fig = generate_wordcloud(cleaned_text)
                    st.pyplot(fig)
                    
                with tab2:
                    st.subheader("수집된 댓글 목록")
                    df = pd.DataFrame(comments, columns=["댓글 내용"])
                    st.dataframe(df, use_container_width=True)
    else:
        st.warning("유튜브 링크를 먼저 입력해주세요.")
