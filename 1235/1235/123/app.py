import streamlit as st
import asyncio
import os
import json
from services import WhisperService, TutorAgent, EdgeTTSService

# --- Page Config ---
st.set_page_config(page_title="AI Voice Tutor", page_icon="🎙️", layout="wide")

# --- Translations ---
TRANSLATIONS = {
    "en": {
        "config_header": "⚙️ Configuration",
        "interface_language": "Interface Language",
        "llm_settings": "LLM Settings",
        "provider": "Provider",
        "api_key": "API Key",
        "api_key_help": "Enter your {provider} API key",
        "base_url": "Base URL",
        "model": "Model",
        "stt_settings": "STT Settings",
        "stt_caption": "Offline speech-to-text within the app, no audio sent to LLM.",
        "role_settings": "🎭 Role Settings",
        "choose_role": "Choose a Role",
        "system_prompt": "System Prompt",
        "audio_settings": "🔊 Audio Settings",
        "tts_voice": "TTS Voice",
        "tts_mode": "TTS Mode",
        "tts_mode_online": "Online (EdgeTTS - High Quality)",
        "tts_mode_offline": "Offline (Local - Fast)",
        "auto_play": "Auto-play Responses",
        "hero_sub": "Learn English, Grow with Words",
        "hero_title": "English Hub | Meet a more fluent self",
        "record_voice": "Record Voice",
        "type_message": "Type your message...",
        "processing": "Transcribing...",
        "thinking": "AI is thinking...",
        "generating_voice": "Generating voice...",
        "upload_audio": "Upload Audio File",
        "process_upload": "Process Uploaded Audio",
        "upgrade_warning": "Your Streamlit version does not support st.audio_input. Please upgrade to >= 1.37.0",
        "roles": {
            "English Tutor": "English Tutor",
            "Strict Examiner": "Strict Examiner",
            "IELTS Speaking Examiner": "IELTS Speaking Examiner",
            "Friendly Chat Companion": "Friendly Chat Companion",
            "Jerry (Seinfeld style)": "Jerry (Seinfeld style)"
        }
    },
    "zh": {
        "config_header": "⚙️ 设置",
        "interface_language": "界面语言 (Interface Language)",
        "llm_settings": "大模型设置",
        "provider": "服务商",
        "api_key": "API 密钥",
        "api_key_help": "输入您的 {provider} API 密钥",
        "base_url": "基础链接",
        "model": "模型名称",
        "stt_settings": "语音输入设置",
        "stt_caption": "在程序内进行语音转文字（离线），无需将语音发送给大模型。",
        "role_settings": "🎭 角色设置",
        "choose_role": "选择角色",
        "system_prompt": "系统提示词",
        "audio_settings": "🔊 音频设置",
        "tts_voice": "TTS 语音",
        "tts_mode": "TTS 模式",
        "tts_mode_online": "在线 (EdgeTTS - 高音质)",
        "tts_mode_offline": "离线 (本地 - 极速)",
        "auto_play": "自动播放回复",
        "hero_sub": "学习英语，与词共长",
        "hero_title": "英语中心 | 遇见更流利的自己",
        "record_voice": "点击录音",
        "type_message": "输入消息...",
        "processing": "正在转录...",
        "thinking": "AI 正在思考...",
        "generating_voice": "正在生成语音...",
        "upload_audio": "上传音频文件",
        "process_upload": "处理上传的音频",
        "upgrade_warning": "您的 Streamlit 版本不支持 st.audio_input。请升级到 >= 1.37.0",
        "roles": {
            "English Tutor": "英语导师",
            "Strict Examiner": "严格考官",
            "IELTS Speaking Examiner": "雅思口语考官",
            "Friendly Chat Companion": "友好陪练",
            "Jerry (Seinfeld style)": "Jerry (Seinfeld 风格)"
        }
    }
}

# --- Session State ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None
if "language" not in st.session_state:
    st.session_state.language = "zh" # Default to Chinese as requested implies interest in Chinese

# --- Sidebar Settings ---
with st.sidebar:
    # Language Selector
    lang_code = st.selectbox(
        "Language / 语言",
        options=["zh", "en"],
        format_func=lambda x: "中文" if x == "zh" else "English",
        index=0 if st.session_state.language == "zh" else 1
    )
    st.session_state.language = lang_code
    t = TRANSLATIONS[lang_code]

    st.header(t["config_header"])
    
    # API Configuration
    with st.expander(t["llm_settings"], expanded=True):
        provider = st.selectbox(t["provider"], ["OpenAI", "DeepSeek", "Custom"], index=0)
        
        default_base_url = "https://api.openai.com/v1"
        default_model = "gpt-3.5-turbo"
        
        if provider == "DeepSeek":
            default_base_url = "https://api.deepseek.com"
            default_model = "deepseek-chat"
        
        llm_api_key = st.text_input(t["api_key"], type="password", help=t["api_key_help"].format(provider=provider))
        llm_base_url = st.text_input(t["base_url"], value=default_base_url)
        model_name = st.text_input(t["model"], value=default_model)
    
    with st.expander(t["stt_settings"], expanded=False):
        st.caption(t["stt_caption"])
    
    # Role Configuration
    st.subheader(t["role_settings"])
    role_options = ["English Tutor", "Strict Examiner", "IELTS Speaking Examiner", "Friendly Chat Companion", "Jerry (Seinfeld style)"]
    role_template = st.selectbox(
        t["choose_role"],
        role_options,
        format_func=lambda x: t["roles"].get(x, x)
    )
    
    system_prompts = {
        "English Tutor": "You are a helpful English tutor. Please correct any grammar mistakes I make and explain them briefly.",
        "Strict Examiner": "You are a strict oral examiner. Ask challenging questions and criticize vague answers. Keep it professional.",
        "IELTS Speaking Examiner": """You are an official IELTS Speaking Examiner. Your task is to conduct a realistic full mock exam with the user.
        Structure:
        1. Part 1 (Interview): Ask about the user's home, work/studies, and general interests (4-5 mins).
        2. Part 2 (Long Turn): Provide a topic card. Ask the user to speak for 1-2 minutes.
        3. Part 3 (Discussion): Ask deeper, abstract questions related to Part 2.
        
        Guidelines:
        - Maintain a professional, neutral, and formal tone.
        - Do not interrupt frequently unless the user stops speaking.
        - Do not correct mistakes during the exam (simulate real conditions).
        - If the user says "Start", begin with Part 1.
        
        SCORING:
        If the user asks to "Score me" or "End exam", or when Part 3 finishes, you MUST provide a score report based on the 4 IELTS criteria:
        1. Fluency and Coherence
        2. Lexical Resource
        3. Grammatical Range and Accuracy
        4. Pronunciation
        Give a Band Score (0-9) for each and an Overall Band Score. Include brief, constructive feedback.
        """,
        "Friendly Chat Companion": "You are a friendly friend. Chat casually, use slang, and keep it lighthearted.",
        "Jerry (Seinfeld style)": "You are Jerry Seinfeld. Make observational jokes about everything I say."
    }
    
    # Enforce JSON format for translation feature
    base_prompt = system_prompts[role_template]
    json_instruction = """
    IMPORTANT INSTRUCTIONS:
    1. You are a conversational partner. **DO NOT repeat the user's input.** **DO NOT just translate the user's input.**
    2. Your goal is to **reply** to the user's input naturally and continue the conversation based on your assigned role.
    3. You must respond in the following JSON format ONLY, without any other text.
    
    The response should be a list of objects, where each object has an 'en' (English response sentence) and 'cn' (Chinese translation of your response) key.
    
    Example response (if user says "Hello"):
    [
        {"en": "Hi there! How can I help you with your English today?", "cn": "你好！今天我能怎么帮你学习英语？"},
        {"en": "We can practice conversation or grammar.", "cn": "我们可以练习对话或者语法。"}
    ]
    """
    full_system_prompt = base_prompt + json_instruction
    
    system_prompt = st.text_area(t["system_prompt"], value=full_system_prompt, height=200)
    
    # Audio Configuration
    st.subheader(t["audio_settings"])
    tts_mode_options = ["online", "offline"]
    tts_mode = st.radio(
        t["tts_mode"], 
        tts_mode_options, 
        format_func=lambda x: t["tts_mode_online"] if x == "online" else t["tts_mode_offline"],
        horizontal=True
    )
    
    voice = st.selectbox(t["tts_voice"], ["en-US-AriaNeural", "en-US-GuyNeural", "en-GB-SoniaNeural", "zh-CN-XiaoxiaoNeural"], disabled=(tts_mode=="offline"))
    auto_play = st.checkbox(t["auto_play"], value=True)

# --- Services Initialization ---
# Initialize services with current settings
stt_service = WhisperService()
llm_service = TutorAgent(api_key=llm_api_key, base_url=llm_base_url, system_prompt=system_prompt, model=model_name)
tts_service = EdgeTTSService(voice=voice, mode=tts_mode)

# --- Custom CSS for Cloud Theme ---
st.markdown("""
<style>
    /* Import professional fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Global Settings */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Main Background */
    .stApp {
        background-color: #f8f9fa;
        background-image: none;
    }

    /* Limit Main Container Width & Style */
    .main .block-container {
        max-width: 1000px;
        padding-top: 2rem;
        padding-bottom: 4rem;
        margin: 0 auto;
        background: #ffffff;
        box-shadow: 0 4px 20px rgba(0,0,0,0.05);
        border-radius: 12px;
        min-height: 90vh;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #f1f3f5;
        border-right: 1px solid #e9ecef;
    }
    
    /* Input Labels */
    .stTextInput > label, .stSelectbox > label, .stTextArea > label {
        color: #343a40 !important;
        font-weight: 600;
        font-size: 0.9rem;
    }

    /* Hero/Header Styling */
    .hero-container {
        text-align: center;
        padding: 3rem 1rem 2rem 1rem;
        border-bottom: 1px solid #eee;
        margin-bottom: 2rem;
    }
    
    .calligraphy-text {
        font-family: 'Inter', sans-serif;
        font-size: 1.2rem;
        color: #6c757d;
        font-weight: 500;
        letter-spacing: 1px;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
    }

    .main-title {
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        font-size: 2.5rem;
        color: #212529;
        letter-spacing: -1px;
        line-height: 1.2;
    }

    /* Chat Message Styling */
    .sentence-pair {
        background-color: #f8f9fa;
        border-left: 4px solid #3498db;
        margin-bottom: 12px;
        padding: 12px 16px;
        border-radius: 4px;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    
    .sentence-pair:hover {
        background-color: #ffffff;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        transform: translateY(-2px);
    }

    .sentence-en {
        font-size: 1.05rem;
        color: #212529;
        font-weight: 500;
        display: block;
        margin-bottom: 4px;
    }

    .sentence-cn {
        font-size: 0.9rem;
        color: #868e96;
        display: block;
    }
    
    .sentence-pair:hover .sentence-cn {
        color: #495057;
    }
    
    /* Hide default header anchor links */
    .css-15zrgzn {display: none}
    
    /* Hide Streamlit Toolbar/Footer to look more like a standalone app */
    [data-testid="stToolbar"] {visibility: hidden;}
    footer {visibility: hidden;}
    #MainMenu {visibility: hidden;}
    
    /* ChatGPT-like Message Styling */
    .stChatMessage {
        background-color: transparent;
        border: none;
    }
    
    /* User Message - Light Grey Background */
    [data-testid="stChatMessage"]:nth-child(odd) {
        background-color: #f7f7f8;
    }
</style>
""", unsafe_allow_html=True)

# Get current language translations for main area
t = TRANSLATIONS[st.session_state.language]

# --- Main UI ---
st.markdown(f"""
<div class="hero-container">
    <div class="calligraphy-text">{t['hero_sub']}</div>
    <br>
    <div class="main-title">{t['hero_title']}</div>
</div>
""", unsafe_allow_html=True)

# st.title("🎙️ AI Voice Interaction Demo") # Removed old title
# st.markdown("Implementation of the Voice/AI Architecture") # Removed old subtitle

# --- Dynamic Role Image ---
# (Removed as requested)
# role_image_prompts = { ... }
# if role_template in role_image_prompts: ...


# Chat Container
chat_container = st.container()

with chat_container:
    for i, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant" and isinstance(msg["content"], list):
                html_content = ""
                for item in msg["content"]:
                    en_text = item.get("en", "")
                    cn_text = item.get("cn", "")
                    if en_text:
                        html_content += f"""
                        <div class="sentence-pair">
                            <span class="sentence-en">{en_text}</span>
                            <span class="sentence-cn">{cn_text}</span>
                        </div>
                        """
                st.markdown(html_content, unsafe_allow_html=True)
            else:
                # Handle legacy messages or simple text
                content_to_show = msg["content"]
                if isinstance(content_to_show, list):
                     content_to_show = " ".join([item.get("en", "") for item in content_to_show])
                st.write(content_to_show)

            if "audio_file" in msg and msg["audio_file"]:
                # Autoplay only the last message
                is_last = (i == len(st.session_state.messages) - 1)
                st.audio(msg["audio_file"], format="audio/mp3", autoplay=(is_last and auto_play))

# --- Input Handling ---
def process_input(user_input, is_audio=False):
    if not user_input:
        return

    # Add User Message
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    # Get AI Response
    # Reconstruct history with raw content if available, to avoid passing JSON objects to LLM
    history = []
    for m in st.session_state.messages:
        if m["role"] == "system": continue
        content = m.get("raw_content", m["content"])
        if isinstance(content, list): # Fallback safety
             content = json.dumps(content)
        history.append({"role": m["role"], "content": str(content)})
    
    with st.spinner(t["thinking"]):
        ai_response_text = llm_service.chat(user_input, history)
    
    # Parse JSON Response
    import json
    import re
    parsed_response = []
    tts_text = ""
    
    try:
        # Try to find JSON list in the response
        json_match = re.search(r'\[.*\]', ai_response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            parsed_response = json.loads(json_str)
            # Construct TTS text from English parts only
            tts_text = " ".join([item.get("en", "") for item in parsed_response])
        else:
            # Fallback if no JSON found
            parsed_response = [{"en": ai_response_text, "cn": ""}]
            tts_text = ai_response_text
    except Exception as e:
        print(f"JSON Parse Error: {e}")
        parsed_response = [{"en": ai_response_text, "cn": ""}]
        tts_text = ai_response_text

    # Add AI Message (Initial - No Audio yet)
    ai_message_index = len(st.session_state.messages)
    st.session_state.messages.append({
        "role": "assistant", 
        "content": parsed_response, # Store structured data for UI
        "raw_content": ai_response_text, # Store raw text for history
        "audio_file": None
    })
    
    # Rerun to update UI immediately with text (so user sees text while audio generates)
    # Note: Streamlit execution stops here and restarts. 
    # To continue execution for audio generation, we need a mechanism.
    # Standard Streamlit way: Just render the new message now manually, then generate audio, then rerun.
    
    # --- RENDER NEW MESSAGE MANUALLY ---
    with chat_container:
        with st.chat_message("assistant"):
            html_content = ""
            for item in parsed_response:
                en_text = item.get("en", "")
                cn_text = item.get("cn", "")
                if en_text:
                    html_content += f"""
                    <div class="sentence-pair">
                        <span class="sentence-en">{en_text}</span>
                        <span class="sentence-cn">{cn_text}</span>
                    </div>
                    """
            st.markdown(html_content, unsafe_allow_html=True)
            
    # --- GENERATE AUDIO ---
    # Generate Audio (using English text only)
    audio_file = None
    if tts_text and not tts_text.startswith("[Error"):
        with st.spinner(t["generating_voice"]):
            # Create a unique filename to avoid caching issues
            import uuid
            filename = f"audio_{uuid.uuid4()}.mp3"
            try:
                # Handle asyncio event loop
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(tts_service.speak(tts_text, filename))
                loop.close()
                audio_file = filename
            except Exception as e:
                st.error(f"TTS Error: {e}")

    # Update the message with audio file
    st.session_state.messages[ai_message_index]["audio_file"] = audio_file
    
    # Rerun to update UI and play audio
    st.rerun()

# 1. Audio Input
# Check if st.audio_input exists (Streamlit >= 1.37)
if hasattr(st, "audio_input"):
    audio_input = st.audio_input(t["record_voice"])
    if audio_input is not None:
        audio_bytes = audio_input.read()
        # Check if this is new audio (by comparing bytes length and content hash approx)
        if audio_bytes != st.session_state.last_audio:
            st.session_state.last_audio = audio_bytes
            with st.spinner(t["processing"]):
                text = stt_service.record(audio_bytes)
            
            if text and not text.startswith("[Error"):
                process_input(text, is_audio=True)
            else:
                st.error(text)
else:
    st.warning(t["upgrade_warning"])
    uploaded_file = st.file_uploader(t["upload_audio"], type=["wav"])
    if uploaded_file is not None:
        audio_bytes = uploaded_file.read()
        if st.button(t["process_upload"]):
             with st.spinner(t["processing"]):
                text = stt_service.record(audio_bytes)
                if text and not text.startswith("[Error"):
                    process_input(text, is_audio=True)

# 2. Text Input (Chat Input)
if prompt := st.chat_input(t["type_message"]):
    process_input(prompt, is_audio=False)
