import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import streamlit as st

# ── FFmpeg binary ────────────────────────────────────────────────────────────
def get_ffmpeg():
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None

FFMPEG_BIN = get_ffmpeg()

# ── Sayfa ────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Video Editor", page_icon="🎬", layout="centered")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=DM+Mono:wght@400;500&display=swap');
html,body,[class*="css"]{font-family:'Syne',sans-serif;background:#0a0a0f;color:#e8e6f0}
.stApp{background:#0a0a0f}
h1{font-size:2.6rem;font-weight:800;letter-spacing:-1px;
   background:linear-gradient(135deg,#c084fc,#818cf8,#38bdf8);
   -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:0}
.subtitle{font-family:'DM Mono',monospace;font-size:.78rem;color:#6b6b8a;
          letter-spacing:2px;text-transform:uppercase;margin-bottom:2rem}
.info-card{background:#13131e;border:1px solid #2a2a3d;border-radius:12px;
           padding:1rem 1.4rem;margin-bottom:1rem;font-family:'DM Mono',monospace;
           font-size:.82rem;color:#8888aa}
.info-card span{color:#c084fc;font-weight:500}
.stFileUploader>div{border:2px dashed #2a2a3d!important;border-radius:12px!important;
                    background:#10101a!important;transition:border-color .3s}
.stFileUploader>div:hover{border-color:#818cf8!important}
div.stButton>button{width:100%;background:linear-gradient(135deg,#7c3aed,#4f46e5);
    color:#fff;border:none;border-radius:10px;font-family:'Syne',sans-serif;
    font-weight:700;font-size:1rem;padding:.7rem 1.5rem;margin-top:.5rem}
div.stButton>button:hover{opacity:.88}
.status-box{background:#0f1a0f;border:1px solid #1a3a1a;border-radius:10px;
            padding:1rem 1.4rem;font-family:'DM Mono',monospace;font-size:.82rem;
            color:#4ade80;margin-top:1rem}
.error-box{background:#1a0f0f;border:1px solid #3a1a1a;border-radius:10px;
           padding:1rem 1.4rem;font-family:'DM Mono',monospace;font-size:.82rem;
           color:#f87171;margin-top:1rem}
.divider{border:none;border-top:1px solid #1e1e2e;margin:1.5rem 0}
</style>
""", unsafe_allow_html=True)

st.markdown("<h1>🎬 Video Editor</h1>", unsafe_allow_html=True)
st.markdown('<p class="subtitle">Overlay Logo · TACEV Intro · Müzik Fade · Ses Düzenle</p>', unsafe_allow_html=True)

BASE_DIR        = Path(__file__).parent
MUSIC_PATH      = BASE_DIR / "music1.mp3"
TACEV_LOGO_PATH = BASE_DIR / "logo.png"
VIDEO_LOGO_PATH = BASE_DIR / "video_logo.png"

col1, col2, col3 = st.columns(3)
with col1:
    music_ok = MUSIC_PATH.exists()
    st.markdown(f'<div class="info-card">🎵 Müzik: <span>{"✓" if music_ok else "✗ Bulunamadı"}</span></div>', unsafe_allow_html=True)
with col2:
    tacev_ok = TACEV_LOGO_PATH.exists()
    st.markdown(f'<div class="info-card">🏁 TACEV Logo: <span>{"✓" if tacev_ok else "✗ Bulunamadı"}</span></div>', unsafe_allow_html=True)
with col3:
    vlogo_ok = VIDEO_LOGO_PATH.exists()
    st.markdown(f'<div class="info-card">🖼️ Video Logo: <span>{"✓" if vlogo_ok else "✗ Bulunamadı"}</span></div>', unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown("### 📂 Video Seç")
uploaded_video = st.file_uploader("MP4, MOV veya AVI", type=["mp4","mov","avi","mkv"], label_visibility="collapsed")
if uploaded_video:
    st.video(uploaded_video)

st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown("### ⚙️ Render Ayarları")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Orijinal Ses",   "%10",     delta="-90%")
c2.metric("TACEV Logo",     "3 sn",    delta="sona eklenir")
c3.metric("Video Logo",     "Sol üst", delta="video boyunca")
c4.metric("Müzik Fade",     "2 sn",    delta="son 2 sn")
st.markdown('<hr class="divider">', unsafe_allow_html=True)

render_btn = st.button("🚀 Düzenle ve Hazırla")

# ── Video bilgisi ─────────────────────────────────────────────────────────────
def get_video_info(path: Path):
    r = subprocess.run([FFMPEG_BIN, "-i", str(path)], capture_output=True, text=True)
    s = r.stderr
    size = re.search(r"(\d{2,5})x(\d{2,5})", s)
    w = size.group(1) if size else "1280"
    h = size.group(2) if size else "720"
    fps_m = re.search(r"([\d.]+) fps", s)
    fps = fps_m.group(1) if fps_m else "25"
    dur_m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", s)
    dur = (int(dur_m.group(1))*3600 + int(dur_m.group(2))*60 + float(dur_m.group(3))) if dur_m else 10.0
    return w, h, fps, dur

# ── Render: 3 adım, hepsi ultrafast ─────────────────────────────────────────
def render_video(video_bytes: bytes) -> Path:
    tmp    = Path(tempfile.mkdtemp())
    src    = tmp / "input.mp4"
    step1  = tmp / "step1.mp4"   # overlay logo eklenmiş video
    step2  = tmp / "step2.mp4"   # + TACEV logo concat
    output = tmp / "output_final.mp4"

    src.write_bytes(video_bytes)
    w, h, fps, dur = get_video_info(src)

    LOGO_DUR   = 3
    FADE_DUR   = 2
    fade_start = max(dur - FADE_DUR, 0)
    overlay_w  = max(int(int(w) * 0.20), 80)

    # ── Adım 1: Overlay logo + ses düşür + müzik mix + fade ─────────────────
    # Müziği burada video süresiyle sınırla (-t dur), stream_loop ile döngüye al
    fc1 = (
        f"[0:v]scale={w}:{h},fps={fps},format=yuv420p[base];"
        f"[1:v]scale={overlay_w}:-1[vlogo];"
        f"[base][vlogo]overlay=20:20[withlogo];"
        f"[0:a]volume=0.1,afade=t=out:st={fade_start:.3f}:d={FADE_DUR}[vaud];"
        f"[2:a]afade=t=out:st={fade_start:.3f}:d={FADE_DUR}[mfade];"
        f"[vaud][mfade]amix=inputs=2:duration=first:dropout_transition=1[outa]"
    )
    subprocess.run([
        FFMPEG_BIN, "-y",
        "-i", str(src),
        "-loop", "1", "-i", str(VIDEO_LOGO_PATH),
        "-ss", "0", "-t", str(dur), "-i", str(MUSIC_PATH),
        "-filter_complex", fc1,
        "-map", "[withlogo]",
        "-map", "[outa]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(dur),          # kesin video süresiyle bitir, döngüye girme
        str(step1),
    ], check=True, capture_output=True)

    # ── Adım 2: TACEV logo klibini oluştur (3 sn, sessiz) ───────────────────
    tacev_clip = tmp / "tacev.mp4"
    subprocess.run([
        FFMPEG_BIN, "-y",
        "-loop", "1", "-t", str(LOGO_DUR), "-i", str(TACEV_LOGO_PATH),
        "-vf", (
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,"
            f"fps={fps},format=yuv420p"
        ),
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-an",
        "-t", str(LOGO_DUR),
        str(tacev_clip),
    ], check=True, capture_output=True)

    # ── Adım 3: step1 + tacev_clip concat (filter_complex ile) ──────────────
    silence_dur = LOGO_DUR
    fc3 = (
        f"aevalsrc=0:c=stereo:s=44100:d={silence_dur}[silence];"
        f"[0:v][0:a][1:v][silence]concat=n=2:v=1:a=1[outv][outa]"
    )
    subprocess.run([
        FFMPEG_BIN, "-y",
        "-i", str(step1),
        "-i", str(tacev_clip),
        "-filter_complex", fc3,
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        str(output),
    ], check=True, capture_output=True)

    return output

# ── Tetikleme ─────────────────────────────────────────────────────────────────
if render_btn:
    if not uploaded_video:
        st.markdown('<div class="error-box">⚠️ Lütfen önce bir video seçin.</div>', unsafe_allow_html=True)
    elif not tacev_ok:
        st.markdown('<div class="error-box">⚠️ logo.png bulunamadı.</div>', unsafe_allow_html=True)
    elif not vlogo_ok:
        st.markdown('<div class="error-box">⚠️ video_logo.png bulunamadı.</div>', unsafe_allow_html=True)
    elif not music_ok:
        st.markdown('<div class="error-box">⚠️ music1.mp3 bulunamadı.</div>', unsafe_allow_html=True)
    elif not FFMPEG_BIN:
        st.markdown('<div class="error-box">⚠️ FFmpeg bulunamadı. <b>pip install imageio[ffmpeg]</b></div>', unsafe_allow_html=True)
    else:
        with st.spinner("🎞️ Video render ediliyor… (30 sn video için ~20-40 sn beklenir)"):
            try:
                out = render_video(uploaded_video.read())
                st.markdown('<div class="status-box">✅ Tamamlandı! İndirebilirsiniz.</div>', unsafe_allow_html=True)
                with open(out, "rb") as f:
                    st.download_button("⬇️ Videoyu İndir (output_final.mp4)", f.read(),
                                       file_name="output_final.mp4", mime="video/mp4")
            except subprocess.CalledProcessError as e:
                raw = e.stderr
                if isinstance(raw, bytes):
                    raw = raw.decode("utf-8", errors="replace")
                st.markdown(f'<div class="error-box">❌ FFmpeg hatası:<br><pre>{raw[-1500:]}</pre></div>',
                            unsafe_allow_html=True)
            except Exception as ex:
                import traceback
                st.markdown(f'<div class="error-box">❌ Hata: {ex}<br><pre>{traceback.format_exc()[-800:]}</pre></div>',
                            unsafe_allow_html=True)