"""compose: raw 3D frames (upscaled to 1080x1920 if they are smaller), overlays (spray, captions, white-out) and the end
card drawn at full size (held to the last frame; V16C=0 brings back the old dissolve into frame 0); composed by a small process pool (in order) and piped straight
into ffmpeg (no intermediate PNGs on disk) with cache/audio.wav. Same encode settings as v12 (libx264 slow CRF 18,
yuv420p, AAC 256k, faststart).
  python compose.py RAW_DIR OUT_MP4 [workers]"""
import sys, os, subprocess
J = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, J); os.chdir(J)
from multiprocessing import Pool
RAW = sys.argv[1]; _T = None; _F0 = None


def full(T, f):
    from PIL import Image
    im = Image.open(os.path.join(RAW, f"{f:05d}.png")).convert("RGB")
    return im.resize((T.W, T.H), Image.LANCZOS) if im.size != (T.W, T.H) else im


def work(f):
    global _T, _F0
    if _T is None:
        import timeline as T_; _T = T_
    T = _T
    img = T.overlay(full(T, f), f)
    if f / T.FPS >= T.V_CARD:
        if _F0 is None: _F0 = T.overlay(full(T, 0), 0)
        img = T.end_card(img, _F0, f)
    return img.tobytes()


if __name__ == "__main__":
    out = sys.argv[2]; nw = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    import timeline as T
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{T.W}x{T.H}", "-framerate", str(T.FPS), "-i", "-",
           "-i", os.path.join(J, "cache/audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(nw) as pool:
        for f, buf in enumerate(pool.imap(work, range(T.N_TOTAL), chunksize=4)):
            p.stdin.write(buf)
            if f % 300 == 0: print("composed", f, flush=True)
    p.stdin.close(); p.wait(); assert p.returncode == 0
    print("wrote", out, T.N_TOTAL, "frames")
