"""
Streamlit + Vosk Telugu Live Transcriber
----------------------------------------
Features:
1) Upload .wav and transcribe with Vosk (Telugu model)
2) Live microphone transcription using streamlit-webrtc (partial + final captions)
3) Option to download recording from an in-page HTML5 recorder and re-upload
4) Save transcripts and metadata to CSV. Optionally save live audio to .wav

Prerequisites (one-time):
    pip install --upgrade streamlit vosk streamlit-webrtc soundfile av numpy scipy pandas

On Windows, if you face issues with 'av', try:
    pip install av --only-binary=:all:

Download Telugu Vosk model and set the path in load_vosk_model():
- Visit https://alphacephei.com/vosk/models
- Download: vosk-model-te-in-0.42 (Telugu)
- Extract and place so that: C:\\Users\\gadag\\OneDrive\\Desktop\\hack\\models\\vosk-model-te-0.42

Run the app:
    streamlit run app.py
"""

import os
import json
from datetime import datetime
import tempfile

import streamlit as st
import pandas as pd
import numpy as np
import soundfile as sf

# For live mic capture
from streamlit_webrtc import webrtc_streamer, WebRtcMode
import av

# Optional, for high-quality resampling
try:
    from scipy.signal import resample_poly
    _HAS_SCIPY = True
except Exception:
    _HAS_SCIPY = False

import vosk

# -----------------------------
# Global settings
# -----------------------------
SAMPLE_RATE = 16000  # Vosk expects 16 kHz
CSV_FILENAME = "kitchen_talk_data.csv"

st.set_page_config(page_title="Kitchen Talk Recorder – Telugu", page_icon="🎙️", layout="centered")

# -----------------------------
# Model loader (cached)
# -----------------------------
@st.cache_resource(show_spinner=False)
# -----------------------------
# Model loader (cached)
# -----------------------------
@st.cache_resource(show_spinner=False)
def load_vosk_model(model_path: str):
    """Load the Telugu Vosk model from disk. Pass the folder path explicitly."""
    if not os.path.exists(model_path):
        st.error(f"❌ Telugu Vosk model folder not found: {model_path}")
        return None

    try:
        st.info(f"Loading Vosk Telugu model from: {model_path}")
        model = vosk.Model(model_path)
        st.success("✅ Telugu Vosk model loaded successfully!")
        return model
    except Exception as e:
        st.error(f"❌ Error loading model: {e}")
        # Debug: show folder contents
        try:
            st.write("📂 Folder contents:", os.listdir(model_path))
        except Exception as inner_e:
            st.write(f"(Could not list contents: {inner_e})")
        return None


# -----------------------------
# Helpers
# -----------------------------

def save_to_csv(row: dict, csv_filename: str = CSV_FILENAME) -> str:
    df_new = pd.DataFrame([row])
    if os.path.exists(csv_filename):
        df_existing = pd.read_csv(csv_filename)
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    else:
        df_combined = df_new
    df_combined.to_csv(csv_filename, index=False)
    return csv_filename


def _resample_to_16k(audio_float_mono: np.ndarray, from_sr: int) -> np.ndarray:
    """Resample mono float32 audio to 16 kHz using scipy if available, else naive."""
    if from_sr == SAMPLE_RATE:
        return audio_float_mono
    if _HAS_SCIPY:
        # High-quality polyphase resampling
        g = np.gcd(from_sr, SAMPLE_RATE)
        up = SAMPLE_RATE // g
        down = from_sr // g
        return resample_poly(audio_float_mono, up, down)
    # Fallback naive (may impact accuracy slightly)
    ratio = SAMPLE_RATE / float(from_sr)
    idx = (np.arange(int(len(audio_float_mono) * ratio)) / ratio).astype(np.int64)
    idx = np.clip(idx, 0, len(audio_float_mono) - 1)
    return audio_float_mono[idx]


def _decode_audio_file_to_mono_float(path: str) -> tuple[np.ndarray, int]:
    """Decode arbitrary audio (wav/webm/ogg/mp3/m4a) to mono float32 and return (audio, sample_rate).
    Tries soundfile first (for PCM WAV), falls back to PyAV (ffmpeg) when needed.
    """
    # First try soundfile (fast for WAV/FLAC/OGG supported by libsndfile)
    try:
        data, sr = sf.read(path)
        if data.ndim > 1:
            data = data.mean(axis=1)
        data = data.astype("float32")
        return data, int(sr)
    except Exception:
        pass

    # Fallback: decode with PyAV (requires ffmpeg backend)
    try:
        container = av.open(path)
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            raise RuntimeError("No audio stream found")
        stream = audio_streams[0]
        decoded = []
        sr = stream.rate or 48000
        for frame in container.decode(stream):
            # Convert to numpy
            arr = frame.to_ndarray()
            # arr shape can be (channels, samples) or (samples,) depending on layout
            if arr.ndim == 2:
                # Make mono by averaging channels
                if arr.shape[0] < arr.shape[1]:
                    # (channels, samples)
                    arr = arr.mean(axis=0)
                else:
                    # (samples, channels)
                    arr = arr.mean(axis=1)
            arr = arr.astype("float32")
            # Normalize 16-bit/24-bit if needed (PyAV returns float by default, so safe)
            decoded.append(arr)
        container.close()
        if not decoded:
            raise RuntimeError("No audio frames decoded")
        audio = np.concatenate(decoded)
        return audio, int(sr)
    except Exception as exc:
        raise RuntimeError(f"Unable to decode audio with PyAV: {exc}")


def process_uploaded_audio(wav_path: str, model: vosk.Model) -> str:
    """Transcribe an audio file on disk using Vosk (handles many formats)."""
    try:
        audio_data, sr = _decode_audio_file_to_mono_float(wav_path)
        if not np.isfinite(audio_data).any() or audio_data.size == 0:
            st.error("Decoded audio is empty or invalid.")
            return ""

        duration_in = len(audio_data) / float(sr)
        st.caption(f"Decoded: sr={sr}Hz, duration={duration_in:.2f}s, peak={float(np.max(np.abs(audio_data))):.3f}")

        audio_16k = _resample_to_16k(audio_data, sr)
        duration = len(audio_16k) / float(SAMPLE_RATE)

        # Short audio check
        if duration < 0.5:
            st.warning("Audio is too short (<0.5s). Please record a longer sample.")
            return ""

        # Normalize gain if audio is very quiet (RMS-based normalization)
        rms_before = float(np.sqrt(np.mean(np.square(audio_16k)))) + 1e-12
        target_rms = 0.05
        if rms_before < (target_rms * 0.5):
            gain = target_rms / rms_before
            gain = float(np.clip(gain, 1.0, 20.0))
            audio_16k = np.clip(audio_16k * gain, -1.0, 1.0)
            st.info(f"Applied gain x{gain:.1f} (RMS {rms_before:.4f} → target {target_rms})")
        else:
            st.caption(f"Audio RMS {rms_before:.4f} (sufficient)")

        rms_after = float(np.sqrt(np.mean(np.square(audio_16k))))
        peak_after = float(np.max(np.abs(audio_16k)))
        st.caption(f"Post-normalize: duration={duration:.2f}s, RMS={rms_after:.4f}, peak={peak_after:.3f}")

        # Silence detection after normalization
        if rms_after < 0.01:
            st.warning("Audio appears to be near-silent after normalization. Check mic/volume and try re-recording.")
            return ""

        audio_int16 = (np.clip(audio_16k, -1.0, 1.0) * 32767).astype(np.int16)

        rec = vosk.KaldiRecognizer(model, SAMPLE_RATE)
        try:
            rec.SetWords(True)
        except Exception:
            pass

        chunk = 4000
        out_text = []

        progress = st.progress(0)
        status = st.empty()
        total = len(audio_int16)
        for i in range(0, total, chunk):
            part = audio_int16[i:i+chunk]
            if rec.AcceptWaveform(part.tobytes()):
                res = json.loads(rec.Result())
                if res.get("text"):
                    out_text.append(res["text"])  # already tokenized
            progress.progress(min((i + chunk) / total, 1.0))
            status.text(f"Processing... {(i+chunk)/total*100:.1f}%")

        final = json.loads(rec.FinalResult())
        if final.get("text"):
            out_text.append(final["text"])

        progress.empty(); status.empty()
        return (" ".join(out_text)).strip()
    except Exception as e:
        st.error(f"Error during transcription: {e}")
        return ""

# -----------------------------
# UI – Title & Intro
# -----------------------------
st.title("Kitchen Talk Recorder 🎙️ (Telugu)")
st.write(
    "Record or upload your recipe narration in **Telugu**. Get live captions, edit text, and save to CSV for your dataset."
)

# -----------------------------
# Metadata (used for both flows)
# -----------------------------
with st.sidebar:
    st.header("Recipe Metadata")
    recipe_name = st.text_input("Recipe Name", placeholder="e.g., పులిహోర / Pulihora")
    contributor_name = st.text_input("Your Name")
    recipe_instructions = st.text_area("Recipe Instructions (optional)", height=120, placeholder="Copy/paste the recipe steps…")
    st.divider()
    st.subheader("Model Settings")
    default_model_path = os.path.join(os.path.dirname(__file__), "models", "vosk-model-small-te-0.42")
    user_model_path = st.text_input(
        "Vosk model folder",
        value=default_model_path,
        help="Path to the Vosk Telugu model folder (e.g., vosk-model-small-te-0.42 or vosk-model-te-in-1.42)",
    )
    st.caption("Tip: The full model (vosk-model-te-in-0.42/1.42) recognizes better than the small model.")

# Session state
if "transcribed_text" not in st.session_state:
    st.session_state.transcribed_text = ""
if "live_text" not in st.session_state:
    st.session_state.live_text = ""
if "live_partial" not in st.session_state:
    st.session_state.live_partial = ""
if "live_audio_path" not in st.session_state:
    st.session_state.live_audio_path = None

model = load_vosk_model(user_model_path)

# -----------------------------
# Section A: Live Microphone Transcription
# -----------------------------
st.header("A) Live Transcription (Microphone)")
st.caption("Uses your mic with WebRTC. Chrome recommended.")

# Audio Processor for live mode
class LiveAudioProcessor:
    def __init__(self) -> None:
        self.model = model
        if self.model is None:
            # Keep a flag so we don't crash; UI will show the error above.
            self.recognizer = None
        else:
            self.recognizer = vosk.KaldiRecognizer(self.model, SAMPLE_RATE)
        self.final_text = ""
        self.partial_text = ""
        self.collected_int16 = []  # store int16 blocks if you want to save WAV
        self._last_from_sr = None

    def recv_audio(self, frame: av.AudioFrame) -> av.AudioFrame:
        if self.recognizer is None:
            return frame
        # Convert to mono float32
        audio = frame.to_ndarray().astype("float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=0)
        from_sr = frame.sample_rate or 48000
        self._last_from_sr = from_sr
        audio_16k = _resample_to_16k(audio / (np.max(np.abs(audio)) + 1e-9), from_sr)
        audio_int16 = (np.clip(audio_16k, -1.0, 1.0) * 32767).astype(np.int16)
        self.collected_int16.append(audio_int16)

        if self.recognizer.AcceptWaveform(audio_int16.tobytes()):
            res = json.loads(self.recognizer.Result())
            if res.get("text"):
                self.final_text += res["text"] + " "
        else:
            partial = json.loads(self.recognizer.PartialResult())
            self.partial_text = partial.get("partial", "")
        return frame

# Start WebRTC streamer
ctx = webrtc_streamer(
    key="telugu-stt",
    mode=WebRtcMode.SENDONLY,
    audio_processor_factory=LiveAudioProcessor,
    media_stream_constraints={"audio": True, "video": False},
    async_processing=True,
)

# Live captions display
partial_box = st.empty()
final_box = st.empty()

if ctx and ctx.state.playing and ctx.audio_processor:
    st.session_state.live_partial = ctx.audio_processor.partial_text
    st.session_state.live_text = ctx.audio_processor.final_text

partial_box.info(st.session_state.live_partial or "(partial words appear here…)")
final_box.success(st.session_state.live_text or "(final transcript appears here…)")

# Controls for using/saving live output
cols = st.columns(3)
with cols[0]:
    if st.button("⬇️ Use Live Transcript in Editor"):
        st.session_state.transcribed_text = (st.session_state.live_text or "").strip()
        st.success("Copied live transcript into the editor below.")

with cols[1]:
    if ctx and ctx.audio_processor and st.button("💾 Save Live Audio to WAV (optional)"):
        # Stitch collected int16 blocks and write a wav
        samples = np.concatenate(ctx.audio_processor.collected_int16) if ctx.audio_processor.collected_int16 else None
        if samples is not None and len(samples) > 0:
            ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            wav_path = f"live_recording_{ts}.wav"
            # Save as 16kHz mono
            sf.write(wav_path, samples.astype(np.int16), SAMPLE_RATE, subtype='PCM_16')
            st.session_state.live_audio_path = wav_path
            st.success(f"Saved live audio: {wav_path}")
        else:
            st.warning("No audio captured yet.")

with cols[2]:
    if st.button("🧹 Clear Live Transcript"):
        st.session_state.live_text = ""
        st.session_state.live_partial = ""
        if ctx and ctx.audio_processor:
            ctx.audio_processor.final_text = ""
            ctx.audio_processor.partial_text = ""
            ctx.audio_processor.collected_int16 = []
        st.rerun()

st.divider()

# -----------------------------
# Section B: Record in Browser (HTML5) & Download
# -----------------------------
st.header("B) Record in Browser → Download → Upload")
st.caption("Quick in-page recorder. Download the .wav and upload it in the next step.")

rec_html = """
<div style="background-color:#f7f7f7;padding:16px;border-radius:10px;">
  <h4>🎙️ Audio Recorder</h4>
  <button id="startBtn" onclick="startRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#4CAF50;color:white;">Start Recording</button>
  <button id="stopBtn" onclick="stopRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#f44336;color:white;" disabled>Stop Recording</button>
  <button id="playBtn" onclick="playRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#2196F3;color:white;" disabled>Play</button>
  <button id="downloadBtn" onclick="downloadRecording()" style="padding:8px 14px;border:none;border-radius:6px;background:#FF9800;color:white;" disabled>Download</button>
  <div id="status" style="margin-top:8px;">Ready</div>
  <audio id="audioPlayback" controls style="margin-top:10px;display:none;"></audio>
</div>
<script>
let mediaRecorder; let audioChunks=[]; let recordedBlob; let wavBlob; let wavUrl;
async function startRecording(){
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true});
    const options = MediaRecorder.isTypeSupported('audio/webm') ? {mimeType:'audio/webm'} : {};
    mediaRecorder=new MediaRecorder(stream, options);
    audioChunks=[]; recordedBlob=null; wavBlob=null; if(wavUrl){ URL.revokeObjectURL(wavUrl); wavUrl=null; }
    mediaRecorder.ondataavailable=(e)=>{audioChunks.push(e.data)};
    mediaRecorder.onstop=async()=>{
      recordedBlob=new Blob(audioChunks,{type:(options.mimeType||'audio/webm')});
      document.getElementById('status').innerHTML='Converting to WAV…';
      try{
        wavBlob = await convertBlobToWav(recordedBlob, 16000);
        wavUrl = URL.createObjectURL(wavBlob);
        const audio=document.getElementById('audioPlayback');
        audio.src=wavUrl; audio.style.display='block';
        document.getElementById('playBtn').disabled=false;
        document.getElementById('downloadBtn').disabled=false;
        document.getElementById('status').innerHTML='Recording complete. Click Download, then upload below.';
      }catch(err){
        console.error(err);
        document.getElementById('status').innerHTML='Conversion failed: '+err.message;
      }
    };
    mediaRecorder.start();
    document.getElementById('startBtn').disabled=true;
    document.getElementById('stopBtn').disabled=false;
    document.getElementById('status').innerHTML='🔴 Recording…';
  }catch(err){ document.getElementById('status').innerHTML='Mic error: '+err.message; }
}
function stopRecording(){ if(mediaRecorder && mediaRecorder.state==='recording'){ mediaRecorder.stop(); mediaRecorder.stream.getTracks().forEach(t=>t.stop()); document.getElementById('startBtn').disabled=false; document.getElementById('stopBtn').disabled=true; } }
function playRecording(){ document.getElementById('audioPlayback').play(); }
function downloadRecording(){ if(!wavBlob)return; const url=wavUrl||URL.createObjectURL(wavBlob); const a=document.createElement('a'); a.style.display='none'; a.href=url; a.download='recorded_audio.wav'; document.body.appendChild(a); a.click(); document.getElementById('status').innerHTML='Downloaded. Now upload the file below.'; }

async function convertBlobToWav(blob, targetSampleRate){
  const arrayBuf = await blob.arrayBuffer();
  const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  const decoded = await audioCtx.decodeAudioData(arrayBuf.slice(0));
  // Resample to targetSampleRate mono using OfflineAudioContext
  const numChannels = 1;
  const duration = decoded.duration;
  const offlineCtx = new OfflineAudioContext(numChannels, Math.ceil(targetSampleRate * duration), targetSampleRate);
  const src = offlineCtx.createBufferSource();
  // Mixdown to mono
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
  const bytesPerSample = 2; // PCM16
  const blockAlign = 1 * bytesPerSample;
  const buffer = new ArrayBuffer(44 + samples.length * bytesPerSample);
  const view = new DataView(buffer);
  /* RIFF identifier */ writeString(view, 0, 'RIFF');
  /* file length */ view.setUint32(4, 36 + samples.length * bytesPerSample, true);
  /* RIFF type */ writeString(view, 8, 'WAVE');
  /* format chunk identifier */ writeString(view, 12, 'fmt ');
  /* format chunk length */ view.setUint32(16, 16, true);
  /* sample format (raw) */ view.setUint16(20, 1, true);
  /* channel count */ view.setUint16(22, 1, true);
  /* sample rate */ view.setUint32(24, sampleRate, true);
  /* byte rate (sample rate * block align) */ view.setUint32(28, sampleRate * blockAlign, true);
  /* block align (channel count * bytes per sample) */ view.setUint16(32, blockAlign, true);
  /* bits per sample */ view.setUint16(34, 8 * bytesPerSample, true);
  /* data chunk identifier */ writeString(view, 36, 'data');
  /* data chunk length */ view.setUint32(40, samples.length * bytesPerSample, true);
  // write PCM samples
  let offset = 44;
  for (let i = 0; i < samples.length; i++, offset += 2) {
    let s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
  }
  return view;
}
function writeString(view, offset, string){ for (let i = 0; i < string.length; i++) { view.setUint8(offset + i, string.charCodeAt(i)); } }
</script>
"""

st.components.v1.html(rec_html, height=220)

# -----------------------------
# Section C: Upload .wav → Transcribe → Edit → Save
# -----------------------------
st.header("C) Upload & Transcribe")
up = st.file_uploader("Choose an audio file", type=["wav", "webm", "ogg", "mp3", "m4a"], accept_multiple_files=False)

if up is not None:
    st.success("File uploaded.")
    if st.button("🔄 Transcribe Uploaded Audio"):
        if model is None:
            st.stop()
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{up.name.split('.')[-1].lower()}") as tmp:
            tmp.write(up.read())
            tmp_path = tmp.name
        text = process_uploaded_audio(tmp_path, model)
        os.unlink(tmp_path)
        if text:
            st.session_state.transcribed_text = text
            st.success("Transcription complete.")
        else:
            st.warning("No text recognized. Ensure the audio is clear and in Telugu.")

# Editor for the transcript (used for both live and upload flows)
st.subheader("Transcript Editor")
st.session_state.transcribed_text = st.text_area(
    "Edit the transcribed text as needed:",
    value=st.session_state.transcribed_text,
    height=180,
)

# Submit to CSV (common for both flows)
if st.button("✅ Submit to CSV"):
    if not recipe_name or not contributor_name:
        st.error("Please fill 'Recipe Name' and 'Your Name' in the sidebar.")
    else:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = {
            "timestamp": ts,
            "recipe_name": recipe_name,
            "contributor_name": contributor_name,
            "recipe_instructions": recipe_instructions or "",
            "transcribed_text": st.session_state.transcribed_text or "N/A",
            "audio_file": "Live Recording" if st.session_state.live_audio_path is None else st.session_state.live_audio_path,
        }
        # If user uploaded a file, prefer that path label for traceability
        if up is not None:
            row["audio_file"] = f"uploaded:{up.name}"
        csv_path = save_to_csv(row)
        st.success(f"Saved to {csv_path}")
        # Clear text
        st.session_state.transcribed_text = ""

# Show dataset (peek)
if os.path.exists(CSV_FILENAME):
    with st.expander("📄 View saved rows"):
        st.dataframe(pd.read_csv(CSV_FILENAME))
