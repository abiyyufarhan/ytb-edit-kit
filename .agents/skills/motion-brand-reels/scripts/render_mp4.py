import argparse
import os
import subprocess
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description="Render deterministic GSAP HTML animation to MP4 with VO audio.")
    parser.add_argument("--project-dir", required=True, help="Project directory containing index.html and audio/vo_full.wav")
    parser.add_argument("--output", default=None, help="Output MP4 path (default: <project-dir>/render_1080x1920.mp4)")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    project_dir = os.path.abspath(args.project_dir)
    html_path = os.path.join(project_dir, "index.html")
    vo_path = os.path.join(project_dir, "audio", "vo_full.wav")
    out_mp4 = os.path.abspath(args.output) if args.output else os.path.join(project_dir, "render_1080x1920.mp4")

    if not os.path.exists(html_path):
        raise FileNotFoundError(f"Missing {html_path}")
    if not os.path.exists(vo_path):
        raise FileNotFoundError(f"Missing {vo_path}")

    file_url = "file:///" + html_path.replace("\\", "/")

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="msedge", headless=True)
        except Exception:
            browser = p.chromium.launch(headless=True)

        page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
        page.goto(file_url, wait_until="networkidle")
        page.wait_for_function("() => window.__READY === true")
        page.evaluate("() => document.fonts.ready")

        duration = float(page.evaluate("() => window.__DURATION"))
        total_frames = int(round(duration * args.fps))
        print(f"Rendering {total_frames} frames ({duration:.3f}s @ {args.fps}fps, {args.width}x{args.height})...")

        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "-r",
            str(args.fps),
            "-i",
            "-",
            "-i",
            vo_path,
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            out_mp4,
        ]
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

        for frame_idx in range(total_frames):
            t = frame_idx / args.fps
            page.evaluate("(t) => window.seekTo(t)", t)
            png_bytes = page.screenshot(type="png")
            proc.stdin.write(png_bytes)
            if frame_idx % 150 == 0:
                print(f"  frame {frame_idx}/{total_frames} ({t:.2f}s)")

        proc.stdin.close()
        ret = proc.wait()
        browser.close()

        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")
        print(f"Done! Output: {out_mp4}")


if __name__ == "__main__":
    main()
