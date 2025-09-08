import os
import json
import random
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv

# --- 초기 설정 ---
# .env 파일에서 환경 변수 로드
load_dotenv()

# Streamlit 페이지 설정
st.set_page_config(
    page_title="탈출! 텍스트 RPG",
    page_icon="🏃",
    layout="centered"
)

# OpenAI 클라이언트 초기화
# Streamlit의 secrets 관리 기능을 사용하거나 .env 파일 사용
# try:
    # api_key = st.secrets.get("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY"))
    # if not api_key:
    #     st.error("OpenAI API 키가 설정되지 않았습니다. .env 파일 또는 Streamlit secrets에 키를 추가해주세요.")
    #     st.stop()
client = OpenAI()
# except Exception:
#     st.error("OpenAI 라이브러리를 초기화하는 데 실패했습니다.")
#     st.stop()


# --- UI 스타일링 ---
def set_style():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700&display=swap');
        
        html, body, [class*="st-"] {
            font-family: 'Noto Sans KR', sans-serif;
        }
        
        .stApp {
            background-color: #1E1E1E;
            color: #E0E0E0;
        }
        
        .stButton>button {
            border-radius: 10px;
            border: 2px solid #4A4A4A;
            background-color: #2A2A2A;
            color: #E0E0E0;
            transition: all 0.2s ease-in-out;
            width: 100%;
            margin-bottom: 10px;
        }
        
        .stButton>button:hover {
            border-color: #00A1FF;
            color: #FFFFFF;
            background-color: #007ACC;
        }

        .stProgress > div > div > div > div {
            background-color: #00A1FF;
        }
        
        [data-testid="stMetric"] {
            background-color: #2A2A2A;
            border-radius: 10px;
            padding: 15px;
            text-align: center;
        }

        .situation-box {
            background-color: #2A2A2A;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            border-left: 5px solid #00A1FF;
        }

        .result-box {
            background-color: #2A2A2A;
            border-radius: 10px;
            padding: 15px;
            margin-top: 15px;
            font-style: italic;
        }
        
        .ending-title {
            text-align: center;
            font-size: 2.5em;
            font-weight: bold;
        }
    </style>
    """, unsafe_allow_html=True)

# --- 핵심 게임 로직 (기존 코드 재사용 및 수정) ---

def get_keywords(place):
    keywords_by_place = {
        "회사": ["부장", "회의", "보고서", "야근", "동료", "복사기"],
        "본가": ["거실", "제사", "전 부치기", "사촌", "어른들의 잔소리", "부엌"],
        "학원": ["선생님", "시험지", "자습실", "과제", "문제집", "감독"],
        "학교": ["교실", "체육관", "급식실", "칠판", "친구", "선생님"],
    }
    return keywords_by_place.get(place, [])

def get_scenario(place, energy, used_situations, score):
    keywords = ", ".join(get_keywords(place))
    prompt = f"""
당신은 텍스트 RPG 어드벤처 마스터입니다.
플레이어는 '{place}'에서 탈출하려고 합니다.

⚠️ '{place}' 관련 상황만 묘사하세요.
상황과 선택지에는 키워드 2개 이상 포함: {keywords}

현재 플레이어 에너지: {energy} / 현재 점수: {score}

새로운 상황과 3~4개의 선택지를 제시하세요.
각 선택지에는 반드시 'action', 'energy_change', 'result' ("계속"/"성공"/"실패"),
'success_reason' 또는 'failure_reason' 필드를 포함해야 합니다.
가능하다면 회복 아이템('item' 필드), 특수 아이템, 보너스/위험 이벤트를 포함하세요.

반드시 JSON 형식만 출력하세요. 다른 부가적인 설명은 절대 추가하지 마세요.
"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.8
        )
        content = response.choices[0].message.content
        scenario = json.loads(content)

        if "situation" not in scenario or "choices" not in scenario or len(scenario["choices"]) < 3:
            return None
        if scenario["situation"] in used_situations:
            return None
        return scenario
    except Exception as e:
        st.error(f"AI 시나리오 생성 중 오류 발생: {e}")
        return None

# --- Streamlit UI 렌더링 ---

def render_start_screen():
    st.title("🏃 탈출! 텍스트 RPG")
    st.markdown("당신은 예상치 못한 곳에 갇혔습니다. 에너지가 다 떨어지기 전에 탈출하세요!")
    
    place = st.selectbox(
        "어디에서 탈출하시겠습니까?",
        ("회사", "본가", "학원", "학교")
    )
    
    if st.button("탈출 시작", type="primary", use_container_width=True):
        st.session_state.game_state = {
            "place": place,
            "energy": 100,
            "turn": 0,
            "score": 0,
            "used_situations": [],
            "current_scenario": None,
            "last_result": None,
            "game_over": False,
            "ending_message": ""
        }
        st.rerun()

def render_game_screen():
    state = st.session_state.game_state
    
    # --- 상단 상태 바 ---
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="❤️ 에너지", value=f"{state['energy']}/100")
    with col2:
        st.metric(label="⭐ 점수", value=state['score'])
    with col3:
        st.metric(label="🔄 턴", value=state['turn'])
    
    st.progress(state['energy'])
    


    st.markdown("---")

    # --- 시나리오 생성 및 표시 ---
    if not state['current_scenario']:
        with st.spinner("새로운 상황을 생성 중..."):
            scenario = None
            for _ in range(3):
                temp_scenario = get_scenario(
                    state['place'], state['energy'], state['used_situations'],
                    state['score']
                )
                if temp_scenario:
                    scenario = temp_scenario
                    break
            
            if scenario:
                state['current_scenario'] = scenario
                state['used_situations'].append(scenario['situation'])
            else:
                st.error("AI와 통신하여 새로운 상황을 만드는 데 실패했습니다. 게임을 종료합니다.")
                state['game_over'] = True
                state['ending_message'] = "⚠️ AI 통신 오류로 인해 게임이 중단되었습니다."
                st.rerun()
    
    scenario = state['current_scenario']
    
    # 이전 턴 결과 표시
    if state['last_result']:
        st.markdown(f'<div class="result-box">{state["last_result"]}</div>', unsafe_allow_html=True)
        
    st.markdown(f'<div class="situation-box">{scenario["situation"]}</div>', unsafe_allow_html=True)

    # --- 선택지 버튼 ---
    for i, choice in enumerate(scenario.get("choices", [])):
        action_text = f"{choice.get('action', '알 수 없음')} (⚡{choice.get('energy_change', 0)})"
        if st.button(action_text, key=f"choice_{i}"):
            handle_choice(choice)
            st.rerun()

def handle_choice(chosen):
    state = st.session_state.game_state
    state['turn'] += 1

    # 에너지 및 점수 계산
    state['energy'] += chosen.get('energy_change', 0)
    state['energy'] = min(state['energy'], 100)
    
    result = chosen.get('result', '계속')
    reason = chosen.get('success_reason') or chosen.get('failure_reason', "")

    if result == "계속":
        base_prob = max(0.3, 0.8 - (state['turn'] - 1) * 0.05)
        if random.random() <= base_prob:
            result = "성공"
            state['score'] += 5
            reason = reason or "운이 좋게 성공했습니다."
        else:
            result = "실패"
            state['energy'] -= 5
            state['score'] -= 5
            reason = reason or "예상치 못하게 실패했습니다."
    
    if result == "성공":
        state['score'] += 10
        state['energy'] += 5
        reason += " (🎉 보너스: 에너지 +5, 점수 +10)"
    elif result == "실패":
        state['score'] -= 5
        state['energy'] -= 5
        reason += " (💥 페널티: 에너지 -5, 점수 -5)"

    state['last_result'] = f"👉 결과: {result}! ({reason})"
    
    # 다음 턴을 위해 현재 시나리오 초기화
    state['current_scenario'] = None

    # 엔딩 조건 확인
    ending = None
    if state['energy'] <= 0:
        ending = "💀 탈출 실패... 에너지가 모두 소진되었습니다."
    elif state['score'] >= 50:
        ending = "🎉 대성공! 완벽하게 탈출했습니다!"
    elif state['turn'] >= 10:
        ending = "⚠️ 시간이 다 되었지만, 겨우 탈출했습니다."
        
    if ending:
        state['game_over'] = True
        state['ending_message'] = ending

def render_end_screen():
    state = st.session_state.game_state
    
    ending_char = "🎉" if "성공" in state['ending_message'] else "💀" if "실패" in state['ending_message'] else "⚠️"
    
    st.markdown(f'<h1 class="ending-title">{ending_char} 게임 종료 {ending_char}</h1>', unsafe_allow_html=True)
    st.info(state['ending_message'])
    
    st.markdown("### 최종 결과")
    col1, col2 = st.columns(2)
    with col1:
        st.metric(label="❤️ 최종 에너지", value=f"{max(0, state['energy'])}/100")
    with col2:
        st.metric(label="⭐ 최종 점수", value=state['score'])
    
    if st.button("새로운 게임 시작하기", type="primary", use_container_width=True):
        st.session_state.clear()
        st.rerun()

# --- 메인 실행 로직 ---
set_style()

if 'game_state' not in st.session_state:
    render_start_screen()
else:
    if st.session_state.game_state.get("game_over", False):
        render_end_screen()
    else:
        render_game_screen()

