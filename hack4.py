"""
Kitchen Talk Recorder - Telugu Recipe Recording (Local Mode)
------------------------------------------------------------
Fully local app - no login, no API, no failures.
Records audio, accepts transcription, and saves everything
(WAV + metadata JSON) to an output folder on disk.
"""

import os
import json
from datetime import datetime
from pathlib import Path

import streamlit as st
import numpy as np
import soundfile as sf

try:
    from streamlit_webrtc import webrtc_streamer, WebRtcMode
    import av
    WEBRTC_AVAILABLE = True
except ImportError:
    WEBRTC_AVAILABLE = False

from config.settings import PAGE_TITLE, PAGE_ICON, SAMPLE_RATE
from utils.helpers import (
    validate_audio_file,
    save_uploaded_file,
    format_file_size,
    generate_upload_id,
)

# ─── Output folder ────────────────────────────────────────────────────────────
OUTPUT_DIR = Path("recordings")
OUTPUT_DIR.mkdir(exist_ok=True)


# ─── Session state ────────────────────────────────────────────────────────────

def init_state():
    defaults = {
        "transcribed_text": "",
        "live_audio_path": None,
        "saved_recordings": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ─── Save recording locally ───────────────────────────────────────────────────

def save_recording_locally(
    audio_path: str,
    recipe_name: str,
    contributor_name: str,
    transcribed_text: str,
    recipe_instructions: str,
    audio_source: str,
) -> tuple[bool, str]:
    """Copy audio + write metadata JSON into OUTPUT_DIR."""
    try:
        uid = generate_upload_id()[:8]
        ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
        stem = f"{ts}_{uid}"

        # Destination audio file
        ext = Path(audio_path).suffix or ".wav"
        dest_audio = OUTPUT_DIR / f"{stem}{ext}"
        dest_meta  = OUTPUT_DIR / f"{stem}.json"

        # Copy audio
        with open(audio_path, "rb") as src, open(dest_audio, "wb") as dst:
            dst.write(src.read())

        # Write metadata
        meta = {
            "recipe_name":        recipe_name,
            "contributor_name":   contributor_name,
            "transcribed_text":   transcribed_text,
            "recipe_instructions": recipe_instructions,
            "language":           "telugu",
            "audio_source":       audio_source,
            "timestamp":          datetime.now().isoformat(),
            "audio_file":         str(dest_audio),
        }
        dest_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        return True, str(dest_audio)
    except Exception as e:
        return False, str(e)


# ─── Sidebar ──────────────────────────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.header("📝 Recipe Details")
        st.text_input(
            "Recipe Name *",
            placeholder="e.g., పులిహోర / Pulihora",
            key="main_recipe_name",
        )
        st.text_input(
            "Your Name *",
            placeholder="e.g., Lakshmi Devi",
            key="main_contributor_name",
        )
        st.text_area(
            "Recipe Instructions (optional)",
            height=120,
            placeholder="Step-by-step cooking instructions…",
            key="main_recipe_instructions",
        )
        st.caption("Fields marked * are required to save.")
        st.divider()
        st.info(f"📁 Recordings saved to:\n`{OUTPUT_DIR.resolve()}`")

        # Show saved recordings list
        saved = sorted(OUTPUT_DIR.glob("*.json"), reverse=True)
        if saved:
            st.markdown(f"**{len(saved)} recording(s) saved**")
            for jf in saved[:5]:
                try:
                    d = json.loads(jf.read_text(encoding="utf-8"))
                    st.markdown(f"- 🎙️ {d.get('recipe_name','—')} *(by {d.get('contributor_name','—')})*")
                except Exception:
                    pass
            if len(saved) > 5:
                st.caption(f"…and {len(saved)-5} more")


# ─── Main UI ──────────────────────────────────────────────────────────────────

def show_main_app():
    st.title("🎙️ Kitchen Talk Recorder (Telugu)")
    st.markdown(
        "Record your recipe narration in **Telugu** and save it locally on your computer."
    )
    st.success(f"✅ Local mode — recordings saved to `{OUTPUT_DIR.resolve()}`")

    # ── Audio processor for WebRTC ────────────────────────────────────────────
    if WEBRTC_AVAILABLE:
        class LiveAudioProcessor:
            def __init__(self) -> None:
                self.collected_int16 = []

            def recv_audio(self, frame: av.AudioFrame) -> av.AudioFrame:
                audio = frame.to_ndarray().astype("float32")
                if audio.ndim > 1:
                    audio = audio.mean(axis=0)
                from_sr = frame.sample_rate or 48000
                if from_sr != SAMPLE_RATE:
                    ratio = SAMPLE_RATE / float(from_sr)
                    new_len = int(len(audio) * ratio)
                    idx = np.clip(
                        (np.arange(new_len) / ratio).astype(int), 0, len(audio) - 1
                    )
                    audio = audio[idx]
                self.collected_int16.append(
                    (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
                )
                return frame
    else:
        LiveAudioProcessor = None

    # ── Section A: Live Mic ───────────────────────────────────────────────────
    st.header("A) Live Microphone Recording")
    st.caption("Click **START**, allow mic access, speak, then click **STOP** and save.")

    if not WEBRTC_AVAILABLE:
        st.warning("⚠️ `streamlit-webrtc` not available. Install it: `pip install streamlit-webrtc av`")
        ctx = None
    else:
        ctx = webrtc_streamer(
            key="telugu-recorder",
            mode=WebRtcMode.SENDONLY,
            audio_processor_factory=LiveAudioProcessor,
            media_stream_constraints={"audio": True, "video": False},
            async_processing=True,
        )

    col1, col2, col3 = st.columns(3)
    with col1:
        save_btn = st.button("💾 Save Live Recording", key="save_live")
        if save_btn and ctx and ctx.audio_processor:
            chunks = ctx.audio_processor.collected_int16
            if chunks:
                samples = np.concatenate(chunks)
                ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                wav_path = f"live_{ts}.wav"
                sf.write(wav_path, samples, SAMPLE_RATE, subtype="PCM_16")
                st.session_state.live_audio_path = wav_path
                st.success(f"Saved temp: `{wav_path}`")
            else:
                st.warning("No audio captured. Start recording first.")

    with col2:
        if st.button("🧹 Clear", key="clear_live"):
            if ctx and ctx.audio_processor:
                ctx.audio_processor.collected_int16 = []
            st.session_state.live_audio_path = None
            st.rerun()

    with col3:
        lp = st.session_state.live_audio_path
        if lp and os.path.exists(lp):
            with open(lp, "rb") as f:
                st.download_button(
                    "⬇️ Download WAV",
                    data=f,
                    file_name=os.path.basename(lp),
                    mime="audio/wav",
                    key="dl_live",
                )

    st.divider()

    # ── Section B: Browser Recorder ───────────────────────────────────────────
    st.header("B) Browser Audio Recorder")
    st.caption("Record in-browser → Download the WAV → Upload it in section C below.")

    rec_html = """
    <div style="background:#eef3ff;padding:18px;border-radius:12px;border:1px solid #b3c6ff;font-family:sans-serif;">
      <strong style="font-size:15px;">🎙️ Browser Recorder</strong>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
        <button id="startBtn" onclick="startRec()"
          style="padding:8px 20px;border:none;border-radius:8px;background:#22c55e;color:#fff;font-size:14px;cursor:pointer;font-weight:600;">
          ▶ Start
        </button>
        <button id="stopBtn" onclick="stopRec()" disabled
          style="padding:8px 20px;border:none;border-radius:8px;background:#ef4444;color:#fff;font-size:14px;cursor:pointer;font-weight:600;">
          ⏹ Stop
        </button>
        <button id="playBtn" onclick="playRec()" disabled
          style="padding:8px 20px;border:none;border-radius:8px;background:#3b82f6;color:#fff;font-size:14px;cursor:pointer;font-weight:600;">
          ▶ Play
        </button>
        <button id="dlBtn" onclick="downloadRec()" disabled
          style="padding:8px 20px;border:none;border-radius:8px;background:#f97316;color:#fff;font-size:14px;cursor:pointer;font-weight:600;">
          ⬇ Download WAV
        </button>
      </div>
      <div id="status" style="margin-top:10px;font-size:13px;color:#444;">Ready.</div>
      <audio id="player" controls style="margin-top:12px;display:none;width:100%;"></audio>
    </div>
    <script>
    let mr,chunks=[],wavBlob,wavUrl;
    async function startRec(){
      try{
        const s=await navigator.mediaDevices.getUserMedia({audio:true});
        mr=new MediaRecorder(s); chunks=[];
        if(wavUrl){URL.revokeObjectURL(wavUrl);wavUrl=null;}
        mr.ondataavailable=e=>chunks.push(e.data);
        mr.onstop=async()=>{
          const raw=new Blob(chunks,{type:'audio/webm'});
          document.getElementById('status').textContent='Converting…';
          try{
            wavBlob=await toWav(raw,16000);
            wavUrl=URL.createObjectURL(wavBlob);
            const p=document.getElementById('player');
            p.src=wavUrl; p.style.display='block';
            ['playBtn','dlBtn'].forEach(id=>document.getElementById(id).disabled=false);
            document.getElementById('status').textContent='✅ Ready — download then upload below.';
          }catch(e){document.getElementById('status').textContent='Error: '+e.message;}
        };
        mr.start();
        document.getElementById('startBtn').disabled=true;
        document.getElementById('stopBtn').disabled=false;
        document.getElementById('status').textContent='🔴 Recording…';
      }catch(e){document.getElementById('status').textContent='Mic error: '+e.message;}
    }
    function stopRec(){
      if(mr&&mr.state==='recording'){
        mr.stop(); mr.stream.getTracks().forEach(t=>t.stop());
        document.getElementById('startBtn').disabled=false;
        document.getElementById('stopBtn').disabled=true;
      }
    }
    function playRec(){document.getElementById('player').play();}
    function downloadRec(){
      if(!wavBlob)return;
      const a=document.createElement('a');a.href=wavUrl;a.download='recorded_audio.wav';
      document.body.appendChild(a);a.click();document.body.removeChild(a);
      document.getElementById('status').textContent='Downloaded ✅ — now upload below.';
    }
    async function toWav(blob,sr){
      const ab=await blob.arrayBuffer();
      const ac=new(window.AudioContext||window.webkitAudioContext)();
      const dec=await ac.decodeAudioData(ab.slice(0));
      const oc=new OfflineAudioContext(1,Math.ceil(sr*dec.duration),sr);
      const src=oc.createBufferSource();
      const mb=oc.createBuffer(1,dec.length,dec.sampleRate);
      const tmp=new Float32Array(dec.length);
      for(let c=0;c<dec.numberOfChannels;c++){
        const d=dec.getChannelData(c);
        for(let i=0;i<d.length;i++)tmp[i]=(tmp[i]||0)+d[i]/dec.numberOfChannels;
      }
      mb.copyToChannel(tmp,0);src.buffer=mb;src.connect(oc.destination);src.start(0);
      const r=await oc.startRendering();
      return new Blob([encWav(r.getChannelData(0),sr)],{type:'audio/wav'});
    }
    function encWav(s,sr){
      const b=new ArrayBuffer(44+s.length*2),v=new DataView(b);
      const w=(o,t)=>{for(let i=0;i<t.length;i++)v.setUint8(o+i,t.charCodeAt(i));};
      w(0,'RIFF');v.setUint32(4,36+s.length*2,true);w(8,'WAVE');
      w(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);
      v.setUint32(24,sr,true);v.setUint32(28,sr*2,true);v.setUint16(32,2,true);v.setUint16(34,16,true);
      w(36,'data');v.setUint32(40,s.length*2,true);
      let o=44;for(let i=0;i<s.length;i++,o+=2){
        const x=Math.max(-1,Math.min(1,s[i]));v.setInt16(o,x<0?x*0x8000:x*0x7FFF,true);
      }
      return v;
    }
    </script>
    """
    st.components.v1.html(rec_html, height=230)

    st.divider()

    # ── Section C: File Upload ─────────────────────────────────────────────────
    st.header("C) Upload Audio File")
    uploaded_file = st.file_uploader(
        "Choose an audio file (WAV, MP3, M4A, FLAC, WebM, OGG)",
        type=["wav", "mp3", "m4a", "flac", "webm", "ogg"],
    )
    if uploaded_file:
        is_valid, err = validate_audio_file(uploaded_file)
        if not is_valid:
            st.error(err)
        else:
            st.success(f"✅ **{uploaded_file.name}** — {format_file_size(uploaded_file.size)}")

    st.divider()

    # ── Section D: Transcription ───────────────────────────────────────────────
    st.header("D) Telugu Transcription")
    transcribed_text = st.text_area(
        "Type or paste the Telugu transcription:",
        value=st.session_state.transcribed_text,
        height=160,
        placeholder="ఇక్కడ తెలుగు రాయండి… (Type Telugu recipe narration here)",
    )
    st.session_state.transcribed_text = transcribed_text

    st.divider()

    # ── Section E: Save ────────────────────────────────────────────────────────
    st.header("E) Save Recording")

    recipe_name      = st.session_state.get("main_recipe_name", "").strip()
    contributor_name = st.session_state.get("main_contributor_name", "").strip()
    recipe_instructions = st.session_state.get("main_recipe_instructions", "")

    missing = []
    if not recipe_name:
        missing.append("Recipe Name")
    if not contributor_name:
        missing.append("Your Name")
    if not transcribed_text.strip():
        missing.append("Transcription")

    audio_ready = bool(
        uploaded_file or
        (st.session_state.live_audio_path and os.path.exists(st.session_state.live_audio_path))
    )
    if not audio_ready:
        missing.append("Audio (record or upload)")

    if missing:
        st.info(f"Still needed: **{', '.join(missing)}**")

    if st.button("💾 Save Recording to Disk", type="primary", disabled=bool(missing)):
        # Determine audio source
        if uploaded_file:
            audio_path  = save_uploaded_file(uploaded_file)
            audio_src   = "uploaded"
        else:
            audio_path  = st.session_state.live_audio_path
            audio_src   = "live_recording"

        with st.spinner("Saving…"):
            ok, result = save_recording_locally(
                audio_path=audio_path,
                recipe_name=recipe_name,
                contributor_name=contributor_name,
                transcribed_text=transcribed_text,
                recipe_instructions=recipe_instructions,
                audio_source=audio_src,
            )

        if ok:
            st.success(f"🎉 Saved! Audio → `{result}`")
            st.success(f"📄 Metadata JSON saved alongside it.")
            # reset
            st.session_state.transcribed_text = ""
            st.session_state.live_audio_path  = None
            st.balloons()
        else:
            st.error(f"❌ Save failed: {result}")

    # ── Browse saved recordings ────────────────────────────────────────────────
    st.divider()
    st.header("📂 Saved Recordings")

    saved_jsons = sorted(OUTPUT_DIR.glob("*.json"), reverse=True)
    if not saved_jsons:
        st.info("No recordings saved yet. Record something above!")
    else:
        for jf in saved_jsons:
            try:
                d = json.loads(jf.read_text(encoding="utf-8"))
                audio_file = Path(d.get("audio_file", ""))
                with st.expander(
                    f"🎙️ {d.get('recipe_name','Unnamed')} — {d.get('contributor_name','Unknown')} "
                    f"({d.get('timestamp','')[:10]})"
                ):
                    st.markdown(f"**Transcription:** {d.get('transcribed_text','—')}")
                    if d.get("recipe_instructions"):
                        st.markdown(f"**Instructions:** {d.get('recipe_instructions')}")
                    st.caption(f"Source: {d.get('audio_source')} | Language: {d.get('language')}")
                    if audio_file.exists():
                        with open(audio_file, "rb") as af:
                            st.audio(af.read(), format="audio/wav")
                        with open(audio_file, "rb") as af:
                            st.download_button(
                                f"⬇️ Download {audio_file.name}",
                                data=af,
                                file_name=audio_file.name,
                                mime="audio/wav",
                                key=f"dl_{jf.stem}",
                            )
                    else:
                        st.warning("Audio file not found on disk.")
            except Exception as e:
                st.warning(f"Could not read {jf.name}: {e}")


# ─── Entry point ──────────────────────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title=PAGE_TITLE,
        page_icon=PAGE_ICON,
        layout="wide",
    )
    init_state()
    render_sidebar()
    show_main_app()


if __name__ == "__main__":
    main()
