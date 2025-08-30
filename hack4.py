"""
Kitchen Talk Recorder - Telugu Recipe Recording with Swecha Corpus API
---------------------------------------------------------------------
Features:
1) User authentication (login/signup) with OTP support
2) Live microphone transcription using streamlit-webrtc
3) Upload audio files for proc    # User info in sidebar
    with st.sidebar:
        if st.session_state.user_profile and isinstance(st.session_state.user_profile, dict):
            user_name = st.session_state.user_profile.get('name', st.session_state.user_profile.get('phone_number', 'User'))
            st.success(f"👋 Welcome, {user_name}!")
        elif st.session_state.authenticated:
            st.success("👋 Welcome, User!")

        st.info("🔗 Connected to Swecha Corpus API")4) Submit recordings to Swecha Corpus API backend
5) Download recorder for browser-based recording

Prerequisites:
    pip install -r requirements.txt

Setup:
    1. Copy .env.example to .env and configure API_BASE_URL
    2. Run: streamlit run hack4.py
"""

import os
from datetime import datetime

import streamlit as st
import numpy as np
import soundfile as sf

try:
    from streamlit_webrtc import webrtc_streamer, WebRtcMode
    import av

    WEBRTC_AVAILABLE = True
except ImportError:
    WEBRTC_AVAILABLE = False

# Local imports
from config.settings import PAGE_TITLE, PAGE_ICON, LAYOUT, SAMPLE_RATE
from utils.helpers import (
    initialize_session_state,
    validate_audio_file,
    save_uploaded_file,
    cleanup_temp_file,
    format_file_size,
    validate_form_data,
    generate_upload_id,
    calculate_chunks,
)
from utils.api_client import SwechaAPIClient


def show_login_page():
    """Show login page with phone and password options."""
    st.title("🔐 Login to Kitchen Talk Recorder")
    
    # Get API client from session state
    api_client = st.session_state.api_client

    tab1, tab2 = st.tabs(["📱 Phone Login", "🔑 Password Login"])

    with tab1:
        st.subheader("Login with Phone Number")

        col1, col2 = st.columns([3, 1])
        with col1:
            phone = st.text_input(
                "Phone Number", placeholder="+91XXXXXXXXXX", key="login_phone"
            )
        with col2:
            send_otp = st.button(
                "Send OTP", disabled=len(phone) < 10, key="login_send_otp"
            )

        if send_otp and phone:
            with st.spinner("Sending OTP..."):
                success, message = api_client.send_otp_login(phone)
                if success:
                    st.success(message)
                    st.session_state.phone_for_otp = phone
                else:
                    st.error(message)

        if "phone_for_otp" in st.session_state:
            st.info(f"OTP sent to {st.session_state.phone_for_otp}")

            col1, col2 = st.columns([3, 1])
            with col1:
                otp = st.text_input("Enter OTP", max_chars=6, key="login_otp")
            with col2:
                verify_otp = st.button(
                    "Verify OTP", disabled=len(otp) != 6, key="login_verify_otp"
                )

            if verify_otp and otp:
                with st.spinner("Verifying OTP..."):
                    success, message = api_client.verify_otp_login(
                        st.session_state.phone_for_otp, otp
                    )
                    if success:
                        st.success(message)
                        st.session_state.authenticated = True
                        
                        # Get user profile
                        profile_success, profile_data = api_client.get_user_profile()
                        st.session_state.user_profile = profile_data if profile_success else None
                        
                        del st.session_state.phone_for_otp
                        st.rerun()
                    else:
                        st.error(message)

            if st.button("🔄 Resend OTP", key="login_resend_otp"):
                success, message = api_client.send_otp_login(
                    st.session_state.phone_for_otp
                )
                if success:
                    st.success("OTP resent successfully")
                else:
                    st.error(message)

    with tab2:
        st.subheader("Login with Username/Password")

        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button(
            "🔑 Login", disabled=not username or not password, key="login_submit"
        ):
            with st.spinner("Logging in..."):
                success, message = api_client.login(username, password)
                if success:
                    st.success(message)
                    st.session_state.authenticated = True
                    
                    # Get user profile
                    profile_success, profile_data = api_client.get_user_profile()
                    st.session_state.user_profile = profile_data if profile_success else None
                    
                    st.rerun()
                else:
                    st.error(message)


def show_signup_page():
    """Show signup page with phone OTP verification."""
    st.title("📝 Create Account")
    
    # Get API client from session state
    api_client = st.session_state.api_client

    st.subheader("Sign up with Phone Number")

    col1, col2 = st.columns([3, 1])
    with col1:
        phone = st.text_input(
            "Phone Number", placeholder="+91XXXXXXXXXX", key="signup_phone"
        )
    with col2:
        send_otp = st.button(
            "Send OTP", disabled=len(phone) < 10, key="signup_send_otp"
        )

    if send_otp and phone:
        with st.spinner("Sending OTP..."):
            success, message = api_client.send_otp_signup(phone)
            if success:
                st.success(message)
                st.session_state.signup_phone = phone
            else:
                st.error(message)

    if "signup_phone" in st.session_state:
        st.info(f"OTP sent to {st.session_state.signup_phone}")

        name = st.text_input(
            "Full Name", placeholder="Your full name", key="signup_name"
        )
        email = st.text_input(
            "Email (optional)", placeholder="your.email@example.com", key="signup_email"
        )

        col1, col2 = st.columns([3, 1])
        with col1:
            otp = st.text_input("Enter OTP", max_chars=6, key="signup_otp")
        with col2:
            verify_otp = st.button(
                "Create Account",
                disabled=len(otp) != 6 or not name,
                key="signup_verify_otp",
            )

        if verify_otp and otp and name:
            with st.spinner("Creating account..."):
                success, message = api_client.verify_otp_signup(
                    st.session_state.signup_phone, otp, name, email or None
                )
                if success:
                    st.success(message)
                    st.session_state.authenticated = True
                    
                    # Get user profile
                    profile_success, profile_data = api_client.get_user_profile()
                    st.session_state.user_profile = profile_data if profile_success else None
                    
                    del st.session_state.signup_phone
                    st.rerun()
                else:
                    st.error(message)

        if st.button("🔄 Resend OTP", key="signup_resend_otp"):
            success, message = api_client.send_otp_signup(st.session_state.signup_phone)
            if success:
                st.success("OTP resent successfully")
            else:
                st.error(message)


def show_auth_pages():
    """Show authentication pages (login/signup)."""
    st.markdown("## Welcome to Kitchen Talk Recorder")
    st.markdown("Please login or create an account to start recording Telugu recipes.")

    tab1, tab2 = st.tabs(["🔐 Login", "📝 Sign Up"])

    with tab1:
        show_login_page()

    with tab2:
        show_signup_page()


def upload_audio_file(file_path: str, metadata: dict) -> tuple[bool, str]:
    """
    Upload audio file to API in chunks.

    Args:
        file_path: Path to the audio file
        metadata: Metadata for the recording

    Returns:
        Tuple[bool, str]: (success, message)
    """
    # Get API client from session state
    api_client = st.session_state.api_client
    
    try:
        # Get file size and calculate chunks
        file_size = os.path.getsize(file_path)
        total_chunks = calculate_chunks(file_size)
        upload_id = generate_upload_id()

        st.info(f"Uploading file in {total_chunks} chunks...")

        # Create progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()

        # Upload chunks
        for chunk_index in range(total_chunks):
            status_text.text(f"Uploading chunk {chunk_index + 1}/{total_chunks}...")

            success, message = api_client.upload_file_chunk(
                file_path, chunk_index, total_chunks, upload_id
            )

            if not success:
                progress_bar.empty()
                status_text.empty()
                return False, f"Failed to upload chunk {chunk_index + 1}: {message}"

            progress_bar.progress((chunk_index + 1) / total_chunks)

        progress_bar.empty()
        status_text.text("Finalizing upload...")

        # Add total_chunks to metadata for finalization
        final_metadata = metadata.copy()
        final_metadata["total_chunks"] = total_chunks

        # Finalize upload
        success, message = api_client.finalize_record_upload(
            upload_id=upload_id,
            recipe_name=metadata["recipe_name"],
            contributor_name=metadata["contributor_name"],
            transcribed_text=metadata["transcribed_text"],
            recipe_instructions=metadata.get("recipe_instructions"),
            language="telugu",
            metadata=final_metadata,
        )

        status_text.empty()
        return success, message

    except Exception as e:
        return False, f"Upload error: {str(e)}"


def show_main_app():
    """Show the main application interface."""
    # Get API client from session state
    api_client = st.session_state.api_client
    
    st.title("🎙️ Kitchen Talk Recorder (Telugu)")
    st.markdown(
        "Record or upload your recipe narration in **Telugu** and contribute to the Swecha Corpus."
    )

    # User info in sidebar
    with st.sidebar:
        if st.session_state.user_profile:
            st.success(
                f"👋 Welcome, {st.session_state.user_profile.get('name', 'User')}!"
            )

        st.info("� Connected to Swecha Corpus API")

        if st.button("🚪 Logout", key="main_logout"):
            api_client.logout()
            st.session_state.authenticated = False
            st.session_state.user_profile = None
            # Clear other session state
            for key in [
                "transcribed_text",
                "live_text",
                "live_partial",
                "live_audio_path",
            ]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

        st.divider()

        st.header("Recipe Metadata")
        recipe_name = st.text_input(
            "Recipe Name", placeholder="e.g., పులిహోర / Pulihora", key="main_recipe_name"
        )
        contributor_name = st.text_input(
            "Your Name",
            value=(st.session_state.user_profile.get("name", "") 
                   if st.session_state.user_profile and isinstance(st.session_state.user_profile, dict)
                   else ""),
            key="main_contributor_name",
        )
        recipe_instructions = st.text_area(
            "Recipe Instructions (optional)",
            height=120,
            placeholder="Cooking steps...",
            key="main_recipe_instructions",
        )

    # Audio Processor for live mode
    if WEBRTC_AVAILABLE:

        class LiveAudioProcessor:
            def __init__(self) -> None:
                self.final_text = ""
                self.partial_text = ""
                self.collected_int16 = []

            def recv_audio(self, frame: av.AudioFrame) -> av.AudioFrame:
                # Convert to mono float32
                audio = frame.to_ndarray().astype("float32")
                if audio.ndim > 1:
                    audio = audio.mean(axis=0)

                # Resample to 16kHz if needed
                from_sr = frame.sample_rate or 48000
                if from_sr != SAMPLE_RATE:
                    # Simple resampling
                    ratio = SAMPLE_RATE / float(from_sr)
                    new_length = int(len(audio) * ratio)
                    indices = (np.arange(new_length) / ratio).astype(int)
                    indices = np.clip(indices, 0, len(audio) - 1)
                    audio = audio[indices]

                # Convert to int16 and collect
                audio_int16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
                self.collected_int16.append(audio_int16)

                # Note: In a real implementation, you would send this to a transcription service
                # For now, we're just collecting the audio

                return frame
    else:
        LiveAudioProcessor = None

    # Section A: Live Recording
    st.header("A) Live Recording")
    st.caption("Record directly from your microphone")

    if not WEBRTC_AVAILABLE:
        st.warning(
            "⚠️ streamlit-webrtc not installed. Live recording disabled. Please install: pip install streamlit-webrtc"
        )
        ctx = None
    else:
        ctx = webrtc_streamer(
            key="telugu-recorder",
            mode=WebRtcMode.SENDONLY,
            audio_processor_factory=LiveAudioProcessor,
            media_stream_constraints={"audio": True, "video": False},
            async_processing=True,
        )

    # Live recording controls
    col1, col2, col3 = st.columns(3)

    with col1:
        if (
            ctx
            and ctx.audio_processor
            and st.button("💾 Save Live Recording", key="save_live_recording")
        ):
            samples = (
                np.concatenate(ctx.audio_processor.collected_int16)
                if ctx.audio_processor.collected_int16
                else None
            )
            if samples is not None and len(samples) > 0:
                ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                wav_path = f"live_recording_{ts}.wav"
                sf.write(
                    wav_path, samples.astype(np.int16), SAMPLE_RATE, subtype="PCM_16"
                )
                st.session_state.live_audio_path = wav_path
                st.success(f"Saved: {wav_path}")
            else:
                st.warning("No audio captured yet.")

    with col2:
        if st.button("📝 Manual Transcription", key="manual_transcription"):
            transcribed_text = st.text_area(
                "Enter transcription:", height=100, key="manual_transcript"
            )
            if transcribed_text:
                st.session_state.transcribed_text = transcribed_text

    with col3:
        if st.button("🧹 Clear Recording", key="clear_recording"):
            if ctx and ctx.audio_processor:
                ctx.audio_processor.collected_int16 = []
                ctx.audio_processor.final_text = ""
            st.session_state.live_audio_path = None
            st.rerun()

    st.divider()

    # Section B: Browser Recording
    st.header("B) Browser Recording")
    st.caption("Record audio directly in your browser and download")

    # HTML5 Audio Recorder
    rec_html = """
    <div style="background-color:#f7f7f7;padding:16px;border-radius:10px;">
      <h4>🎙️ Audio Recorder</h4>
      <button id="startBtn" onclick="startRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#4CAF50;color:white;">Start Recording</button>
      <button id="stopBtn" onclick="stopRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#f44336;color:white;" disabled>Stop Recording</button>
      <button id="playBtn" onclick="playRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#2196F3;color:white;" disabled>Play</button>
      <button id="downloadBtn" onclick="downloadRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#FF9800;color:white;" disabled>Download</button>
      <div id="status" style="margin-top:8px;">Ready to record</div>
      <audio id="audioPlayback" controls style="margin-top:10px;display:none;"></audio>
    </div>
    <script>
    let mediaRecorder; let audioChunks=[]; let recordedBlob; let wavBlob; let wavUrl;
    async function startRecording(){
      try{
        const stream=await navigator.mediaDevices.getUserMedia({audio:true});
        mediaRecorder=new MediaRecorder(stream);
        audioChunks=[]; recordedBlob=null; wavBlob=null; 
        if(wavUrl){ URL.revokeObjectURL(wavUrl); wavUrl=null; }
        mediaRecorder.ondataavailable=(e)=>{audioChunks.push(e.data)};
        mediaRecorder.onstop=async()=>{
          recordedBlob=new Blob(audioChunks,{type:'audio/webm'});
          document.getElementById('status').innerHTML='Converting to WAV…';
          try{
            wavBlob = await convertBlobToWav(recordedBlob, 16000);
            wavUrl = URL.createObjectURL(wavBlob);
            const audio=document.getElementById('audioPlayback');
            audio.src=wavUrl; audio.style.display='block';
            document.getElementById('playBtn').disabled=false;
            document.getElementById('downloadBtn').disabled=false;
            document.getElementById('status').innerHTML='Recording complete. Download and upload below.';
          }catch(err){
            document.getElementById('status').innerHTML='Conversion failed: '+err.message;
          }
        };
        mediaRecorder.start();
        document.getElementById('startBtn').disabled=true;
        document.getElementById('stopBtn').disabled=false;
        document.getElementById('status').innerHTML='🔴 Recording…';
      }catch(err){ document.getElementById('status').innerHTML='Mic error: '+err.message; }
    }
    function stopRecording(){ 
      if(mediaRecorder && mediaRecorder.state==='recording'){ 
        mediaRecorder.stop(); 
        mediaRecorder.stream.getTracks().forEach(t=>t.stop()); 
        document.getElementById('startBtn').disabled=false; 
        document.getElementById('stopBtn').disabled=true; 
      } 
    }
    function playRecording(){ document.getElementById('audioPlayback').play(); }
    function downloadRecording(){ 
      if(!wavBlob)return; 
      const url=wavUrl||URL.createObjectURL(wavBlob); 
      const a=document.createElement('a'); 
      a.style.display='none'; 
      a.href=url; 
      a.download='recorded_audio.wav'; 
      document.body.appendChild(a); 
      a.click(); 
      document.getElementById('status').innerHTML='Downloaded. Upload the file below.'; 
    }
    
    async function convertBlobToWav(blob, targetSampleRate){
      const arrayBuf = await blob.arrayBuffer();
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const decoded = await audioCtx.decodeAudioData(arrayBuf.slice(0));
      const numChannels = 1;
      const duration = decoded.duration;
      const offlineCtx = new OfflineAudioContext(numChannels, Math.ceil(targetSampleRate * duration), targetSampleRate);
      const src = offlineCtx.createBufferSource();
      const monoBuffer = offlineCtx.createBuffer(1, decoded.length, decoded.sampleRate);
      const tmp = new Float32Array(decoded.length);
      for(let ch=0; ch<decoded.numberOfChannels; ch++){
        const data = decoded.getChannelData(ch);
        for(let i=0;i<data.length;i++){ tmp[i] = (tmp[i]||0) + data[i]/decoded.numberOfChannels; }
      }
      monoBuffer.copyToChannel(tmp, 0);
      src.buffer = monoBuffer;
      src.connect(offlineCtx.destination);
      src.start(0);
      const rendered = await offlineCtx.startRendering();
      const samples = rendered.getChannelData(0);
      const wavBuffer = encodeWav(samples, targetSampleRate);
      return new Blob([wavBuffer], {type:'audio/wav'});
    }
    
    function encodeWav(samples, sampleRate){
      const bytesPerSample = 2;
      const blockAlign = 1 * bytesPerSample;
      const buffer = new ArrayBuffer(44 + samples.length * bytesPerSample);
      const view = new DataView(buffer);
      writeString(view, 0, 'RIFF');
      view.setUint32(4, 36 + samples.length * bytesPerSample, true);
      writeString(view, 8, 'WAVE');
      writeString(view, 12, 'fmt ');
      view.setUint32(16, 16, true);
      view.setUint16(20, 1, true);
      view.setUint16(22, 1, true);
      view.setUint32(24, sampleRate, true);
      view.setUint32(28, sampleRate * blockAlign, true);
      view.setUint16(32, blockAlign, true);
      view.setUint16(34, 8 * bytesPerSample, true);
      writeString(view, 36, 'data');
      view.setUint32(40, samples.length * bytesPerSample, true);
      let offset = 44;
      for (let i = 0; i < samples.length; i++, offset += 2) {
        let s = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
      }
      return view;
    }
    function writeString(view, offset, string){ 
      for (let i = 0; i < string.length; i++) { 
        view.setUint8(offset + i, string.charCodeAt(i)); 
      } 
    }
    </script>
    """

    st.components.v1.html(rec_html, height=220)

    st.divider()

    # Section C: File Upload
    st.header("C) Upload Audio File")

    uploaded_file = st.file_uploader(
        "Choose an audio file",
        type=["wav", "mp3", "m4a", "flac", "webm", "ogg"],
        help="Upload your recorded recipe audio",
    )

    if uploaded_file:
        # Validate file
        is_valid, error_msg = validate_audio_file(uploaded_file)

        if not is_valid:
            st.error(error_msg)
        else:
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            st.info(f"📁 Size: {format_file_size(uploaded_file.size)}")

    st.divider()

    # Section D: Transcription Editor
    st.header("D) Transcription")

    transcribed_text = st.text_area(
        "Enter or edit the transcribed text:",
        value=st.session_state.get("transcribed_text", ""),
        height=150,
        placeholder="Type the Telugu transcription here...",
    )

    st.session_state.transcribed_text = transcribed_text

    # Section E: Submit
    st.header("E) Submit to Swecha Corpus")

    if st.button("🚀 Submit Recording", type="primary"):
        # Validate form data
        is_valid, error_msg = validate_form_data(
            recipe_name, contributor_name, transcribed_text
        )

        if not is_valid:
            st.error(error_msg)
        else:
            # Determine audio file to upload
            audio_file_path = None

            if uploaded_file:
                # Save uploaded file temporarily
                audio_file_path = save_uploaded_file(uploaded_file)
            elif st.session_state.get("live_audio_path") and os.path.exists(
                st.session_state.live_audio_path
            ):
                audio_file_path = st.session_state.live_audio_path

            if not audio_file_path:
                st.error(
                    "No audio file available. Please record or upload audio first."
                )
            else:
                # Prepare metadata
                metadata = {
                    "recipe_name": recipe_name,
                    "contributor_name": contributor_name,
                    "transcribed_text": transcribed_text,
                    "recipe_instructions": recipe_instructions,
                    "timestamp": datetime.now().isoformat(),
                    "audio_source": "uploaded" if uploaded_file else "live_recording",
                }

                # Upload to API
                with st.spinner("Uploading to Swecha Corpus..."):
                    success, message = upload_audio_file(audio_file_path, metadata)

                if success:
                    st.success(f"🎉 {message}")

                    # Clear form
                    st.session_state.transcribed_text = ""
                    if st.session_state.get("live_audio_path"):
                        cleanup_temp_file(st.session_state.live_audio_path)
                        st.session_state.live_audio_path = None

                    st.balloons()
                else:
                    st.error(f"❌ Upload failed: {message}")

                # Clean up temp file if uploaded
                if uploaded_file and audio_file_path:
                    cleanup_temp_file(audio_file_path)


def main():
    """Main application entry point."""
    # Set page config first
    st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout=LAYOUT)
    
    # Initialize session state
    initialize_session_state()
    
    # Get API client from session state
    api_client: SwechaAPIClient = st.session_state.api_client
    
    # Check authentication status
    if not st.session_state.authenticated:
        show_auth_pages()
    else:
        show_main_app()


if __name__ == "__main__":
    main()
