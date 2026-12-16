"""Steps 6 & 8: Fast 1080x1920 Playwright Canvas Renderer + FFmpeg Encoder."""

import base64
import functools
import http.server
import os
import shutil
import socketserver
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from playwright.sync_api import sync_playwright  # type: ignore
except ImportError:
    sync_playwright = None


def _resolve_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for cand in (
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"E:\ffmpeg\bin\ffmpeg.exe",
    ):
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(
        "ffmpeg.exe was not found on PATH or standard folders. Install FFmpeg and add its bin folder to PATH."
    )


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def _start_local_server(directory: Path) -> Tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _drain_stderr(pipe: Any, sink: List[str]) -> None:
    try:
        for line in iter(pipe.readline, b""):
            sink.append(line.decode("utf-8", errors="ignore"))
            if len(sink) > 200:
                del sink[:100]
    except Exception:
        pass
    finally:
        try:
            pipe.close()
        except Exception:
            pass


def render_episode_video(
    project: Dict[str, Any],
    extra_shapes: Dict[str, Any],
    master_audio: Path,
    output_video: Path,
    base_dir: Path,
    cfg: Dict[str, Any],
    video_format: str = "mp4",
    hero_frame_out: Optional[Path] = None,
    progress_cb: Optional[Callable[[str], None]] = None,
    log_fn: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Renders 1080x1920 @ 30fps CFR video from the Canvas 2D renderer using fast JPEG
    frame capture piped into FFmpeg with non-blocking stderr draining.
    """
    if sync_playwright is None:
        raise RuntimeError(
            "playwright is not installed. Run: py -m pip install playwright && py -m playwright install chromium"
        )

    ffmpeg_exe = _resolve_ffmpeg()
    r_cfg = cfg.get("render") or {}
    width = int(r_cfg.get("width", 1080))
    height = int(r_cfg.get("height", 1920))
    fps = int(r_cfg.get("fps", 30))
    basemap = r_cfg.get("basemap", "satellite")
    warmup_ms = min(3000, int(r_cfg.get("tile_warmup_timeout_ms", 3000)))

    html_name = cfg.get("project", {}).get("html_engine", "geoshorts-prototype.html")
    html_path = base_dir / html_name
    if not html_path.exists():
        raise FileNotFoundError(f"Visual engine missing: {html_path}")

    httpd, port = _start_local_server(base_dir)
    url = f"http://127.0.0.1:{port}/{html_name}?hd=1&headless=1&basemap={basemap}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--autoplay-policy=no-user-gesture-required",
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                ],
            )
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.set_default_timeout(15000)

            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_function("() => Boolean(window.GeoShortsAutomation)", timeout=15000)

            page.evaluate(
                "([proj, shapes]) => window.GeoShortsAutomation.loadProject(proj, shapes)",
                [project, extra_shapes],
            )

            for sc in project.get("scenes", []):
                page.evaluate("(t) => window.GeoShortsAutomation.renderAtTime(t)", sc["start"])
            page.evaluate("(ms) => window.GeoShortsAutomation.waitForTiles(ms)", warmup_ms)

            total_frames = max(1, int(round(float(project["duration"]) * fps)))
            hero_idx = min(total_frames - 1, max(0, int(round(1.6 * fps))))
            output_video.parent.mkdir(parents=True, exist_ok=True)

            if video_format == "webm":
                webm_crf = str(r_cfg.get("webm_crf", 26))
                ffmpeg_cmd = [
                    ffmpeg_exe, "-y", "-loglevel", "error",
                    "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                    "-i", str(master_audio),
                    "-c:v", "libvpx-vp9", "-crf", webm_crf, "-b:v", "0",
                    "-deadline", "realtime", "-cpu-used", "6",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "libopus", "-b:a", "128k",
                    "-shortest", str(output_video),
                ]
            else:
                mp4_crf = str(r_cfg.get("mp4_crf", 20))
                mp4_preset = str(r_cfg.get("mp4_preset", "ultrafast"))
                mp4_abr = str(r_cfg.get("mp4_audio_bitrate", "192k"))
                ffmpeg_cmd = [
                    ffmpeg_exe, "-y", "-loglevel", "error",
                    "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                    "-i", str(master_audio),
                    "-c:v", "libx264", "-preset", mp4_preset, "-crf", mp4_crf,
                    "-fps_mode", "cfr",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", mp4_abr,
                    "-movflags", "+faststart",
                    "-shortest", str(output_video),
                ]

            proc = subprocess.Popen(
                ffmpeg_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            assert proc.stdin is not None
            err_lines: List[str] = []
            stderr_thread = threading.Thread(target=_drain_stderr, args=(proc.stderr, err_lines), daemon=True)
            stderr_thread.start()

            t_start_render = time.time()
            if log_fn:
                log_fn(f"Rendering {total_frames} frames @ {fps}fps ({width}x{height} -> .{video_format})...")

            for f_idx in range(total_frames):
                if proc.poll() is not None:
                    stderr_thread.join(timeout=2)
                    browser.close()
                    raise RuntimeError(f"FFmpeg exited early (code {proc.returncode}): {''.join(err_lines)[-500:]}")

                t = f_idx / fps
                data_url: str = page.evaluate(
                    "(t) => { window.GeoShortsAutomation.renderAtTime(t); return document.getElementById('map-canvas').toDataURL('image/jpeg', 0.90); }",
                    t,
                )
                b64_payload = data_url.split(",", 1)[1]
                jpg_bytes = base64.b64decode(b64_payload)

                try:
                    proc.stdin.write(jpg_bytes)
                except OSError as pipe_err:
                    try:
                        proc.stdin.close()
                    except Exception:
                        pass
                    stderr_thread.join(timeout=2)
                    proc.wait()
                    browser.close()
                    raise RuntimeError(f"FFmpeg pipe error ({pipe_err}): {''.join(err_lines)[-500:]}")

                if hero_frame_out is not None and f_idx == hero_idx:
                    hero_frame_out.parent.mkdir(parents=True, exist_ok=True)
                    hero_frame_out.write_bytes(jpg_bytes)

                if f_idx % 30 == 0 or f_idx == total_frames - 1:
                    elapsed = time.time() - t_start_render
                    fps_actual = (f_idx + 1) / max(0.01, elapsed)
                    pct = int((f_idx + 1) / total_frames * 100)
                    msg = f"Rendering frame {f_idx + 1}/{total_frames} ({pct}%) [{fps_actual:.1f} fps]"
                    if log_fn:
                        log_fn(f"  {msg}")
                    if progress_cb:
                        progress_cb(msg)

            proc.stdin.close()
            ret = proc.wait()
            stderr_thread.join(timeout=3)
            browser.close()

            if ret != 0:
                raise RuntimeError(f"FFmpeg encoding failed (exit {ret}): {''.join(err_lines)[-500:]}")

            return {
                "mode": f"headless_native_buffer_{video_format}",
                "width": width,
                "height": height,
                "fps": fps,
                "frames": total_frames,
            }
    finally:
        httpd.shutdown()
        httpd.server_close()