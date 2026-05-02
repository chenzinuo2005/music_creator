import customtkinter as ctk
import threading
import asyncio
import os
import time
import requests
import pygame
from tkinter import filedialog

from dotenv import load_dotenv
load_dotenv('D:/LangChain/music_creator/.env')

from app.agents.video_agent import analyze_video
from app.agents.music_agent import generate_music

MUSIC_SAVE_DIR = "D:/LangChain/music_creator/音乐文件"


class MusicCreatorGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Music Creator")
        self.geometry("480x850")
        ctk.set_appearance_mode("dark")
        self.configure(fg_color=("#1a1a2e", "#1a1a2e"))

        self._music_url = ""
        self._music_path = ""
        self._video_path = ""
        self._analysis_result = ""
        self._is_playing = False
        self._is_paused = False
        pygame.mixer.init()
        os.makedirs(MUSIC_SAVE_DIR, exist_ok=True)
        self.build_ui()

    def _create_card(self, parent, padx=20, pady=8, **kwargs):
        frame = ctk.CTkFrame(parent, corner_radius=12, **kwargs)
        frame.pack(pady=pady, padx=padx, fill="x")
        return frame

    def _card_label(self, card, text, **kwargs):
        label = ctk.CTkLabel(card, text=text, font=("Segoe UI", 12, "bold"), **kwargs)
        label.pack(anchor="w", pady=(12, 4), padx=15)
        return label

    def build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(self, corner_radius=0, fg_color=("#16213e", "#16213e"))
        container.grid(row=0, column=0, sticky="nsew")
        container.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(container, text="Music Creator", font=("Segoe UI", 28, "bold"), text_color=("#e94560", "#e94560"))
        title.pack(pady=(25, 20))

        subtitle = ctk.CTkLabel(container, text="Video to Music Generator", font=("Segoe UI", 11), text_color=("#a0a0a0", "#a0a0a0"))
        subtitle.pack(pady=(0, 25))

        drop_card = self._create_card(container, pady=(0, 8))
        self._card_label(drop_card, "Video File")
        inner_drop = ctk.CTkFrame(drop_card, height=56, corner_radius=8, fg_color=("#0f3460", "#0f3460"))
        inner_drop.pack(pady=(0, 12), padx=15, fill="x")
        inner_drop.pack_propagate(False)
        self.drop_label = ctk.CTkLabel(inner_drop, text="Click to select video", font=("Segoe UI", 13), text_color=("#a0a0a0", "#a0a0a0"))
        self.drop_label.pack(expand=True)
        self.drop_path_label = ctk.CTkLabel(inner_drop, text="", font=("Segoe UI", 8), text_color=("#606060", "#505050"))
        self.drop_path_label.pack(side="bottom", pady=2)
        inner_drop.bind("<Button-1>", self._on_click_frame)

        prompt_card = self._create_card(container)
        self._card_label(prompt_card, "Music Direction (Optional)")
        self.prompt_entry = ctk.CTkEntry(prompt_card, placeholder_text="e.g. Upbeat background music", height=38, corner_radius=8, font=("Segoe UI", 12))
        self.prompt_entry.pack(fill="x", pady=(0, 12), padx=15)

        btn_card = self._create_card(container, pady=15)
        btn_inner = ctk.CTkFrame(btn_card, fg_color="transparent")
        btn_inner.pack(pady=10, padx=15)
        btn_inner.grid_columnconfigure(0, weight=1)
        btn_inner.grid_columnconfigure(1, weight=1)

        self.analyze_btn = ctk.CTkButton(btn_inner, text="Analyze Video", command=self.on_analyze, height=42, corner_radius=10, font=("Segoe UI", 13, "bold"), fg_color=("#0f3460", "#0f3460"), hover_color=("#1a4a7a", "#1a4a7a"))
        self.analyze_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.generate_btn = ctk.CTkButton(btn_inner, text="Generate Music", command=self.on_generate, state="disabled", height=42, corner_radius=10, font=("Segoe UI", 13, "bold"), fg_color=("#e94560", "#e94560"), hover_color=("#c73a54", "#c73a54"))
        self.generate_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        status_card = self._create_card(container)
        status_header = ctk.CTkLabel(status_card, text="Status", font=("Segoe UI", 12, "bold"))
        status_header.pack(anchor="w", pady=(12, 4), padx=15)
        self.status_label = ctk.CTkLabel(status_card, text="Waiting for input...", font=("Segoe UI", 11), text_color=("#808080", "#808080"))
        self.status_label.pack(anchor="w", pady=(0, 12), padx=15)

        result_card = self._create_card(container)
        result_header = ctk.CTkLabel(result_card, text="Result", font=("Segoe UI", 12, "bold"))
        result_header.pack(anchor="w", pady=(12, 4), padx=15)
        self.music_result = ctk.CTkLabel(result_card, text="Waiting for generation...", font=("Segoe UI", 11), text_color=("#606060", "#606060"), justify="left", wraplength=380)
        self.music_result.pack(anchor="w", pady=(0, 8), padx=15)
        self.music_path_label = ctk.CTkLabel(result_card, text="", font=("Segoe UI", 9), text_color=("#505050", "#505050"))
        self.music_path_label.pack(anchor="w", pady=(0, 12), padx=15)

        audio_card = self._create_card(container, pady=(8, 20))
        audio_header = ctk.CTkLabel(audio_card, text="Audio Control", font=("Segoe UI", 12, "bold"))
        audio_header.pack(anchor="w", pady=(12, 8), padx=15)

        audio_btn_inner = ctk.CTkFrame(audio_card, fg_color="transparent")
        audio_btn_inner.pack(pady=(0, 12), padx=15)
        audio_btn_inner.grid_columnconfigure(0, weight=1)
        audio_btn_inner.grid_columnconfigure(1, weight=1)
        audio_btn_inner.grid_columnconfigure(2, weight=1)

        self.play_btn = ctk.CTkButton(audio_btn_inner, text="Play", width=90, height=38, corner_radius=8, command=self._on_play, state="disabled", font=("Segoe UI", 12, "bold"), fg_color=("#0f3460", "#0f3460"), hover_color=("#1a4a7a", "#1a4a7a"))
        self.play_btn.grid(row=0, column=0, padx=(0, 5))
        self.stop_btn = ctk.CTkButton(audio_btn_inner, text="Stop", width=90, height=38, corner_radius=8, command=self._on_stop, state="disabled", font=("Segoe UI", 12, "bold"), fg_color=("#0f3460", "#0f3460"), hover_color=("#1a4a7a", "#1a4a7a"))
        self.stop_btn.grid(row=0, column=1, padx=5)
        self.download_btn = ctk.CTkButton(audio_btn_inner, text="Download", width=90, height=38, corner_radius=8, command=self._on_download, state="disabled", font=("Segoe UI", 12, "bold"), fg_color=("#e94560", "#e94560"), hover_color=("#c73a54", "#c73a54"))
        self.download_btn.grid(row=0, column=2, padx=(5, 0))

    def _on_click_frame(self, event=None):
        path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[("Video Files", "*.mp4 *.avi *.mov *.mkv *.flv"), ("All Files", "*.*")],
        )
        if path:
            self._video_path = path
            self.drop_label.configure(text=os.path.basename(path), text_color=("#e94560", "#e94560"))
            self.drop_path_label.configure(text=path)

    def set_status(self, text):
        self.status_label.configure(text=text)

    def on_analyze(self):
        video_url = self._video_path
        prompt = self.prompt_entry.get().strip()
        if not video_url:
            self.set_status("Please select a video file")
            return

        self.analyze_btn.configure(state="disabled", text="Analyzing...")
        self.set_status("Analyzing video...")
        self._analysis_result = ""

        def run():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            async def drive():
                try:
                    analysis_result = ""
                    async for chunk in analyze_video(video_url, prompt):
                        analysis_result += chunk
                    self.after(0, lambda: self._on_analysis_done(analysis_result))
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    self.after(0, lambda: self.analyze_btn.configure(state="normal", text="Analyze Video"))
                    self.after(0, lambda: self.set_status(f"Analysis failed: {e}"))

            loop.run_until_complete(drive())
            loop.close()

        threading.Thread(target=run, daemon=True).start()

    def _on_analysis_done(self, analysis_result):
        self.analyze_btn.configure(state="normal", text="Analyze Video")
        self._analysis_result = analysis_result
        self.generate_btn.configure(state="normal")
        self.set_status("Analysis complete - click Generate Music")

    def on_generate(self):
        if not self._analysis_result:
            self.set_status("Please analyze video first")
            return

        self.generate_btn.configure(state="disabled", text="Generating...")
        self.set_status("Generating music (approx 2 min)...")

        def run():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            async def drive():
                try:
                    result = await generate_music(self._analysis_result)
                    self.after(0, lambda r=result: self._on_generation_done(r))
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    self.after(0, lambda err=str(e): self._on_generation_error(err))

            loop.run_until_complete(drive())
            loop.close()

        threading.Thread(target=run, daemon=True).start()

    def _on_generation_done(self, result):
        self.generate_btn.configure(state="normal", text="Generate Music")
        if result.get("base_resp", {}).get("status_code") != 0:
            msg = result.get("base_resp", {}).get("status_msg", "Generation failed")
            self.music_result.configure(text=f"Generation failed: {msg}", text_color=("#ff6b6b", "#ff6b6b"))
            self.set_status("Generation failed")
        elif result.get("data") and result["data"].get("audio"):
            self._music_url = result["data"]["audio"]
            self.music_result.configure(text="Generation complete - click Play to preview", text_color=("#69ff94", "#69ff94"))
            self.set_status("Generation complete")
            self.play_btn.configure(state="normal")
            self.download_btn.configure(state="normal")
        else:
            self.music_result.configure(text=str(result), text_color=("#ffb347", "#ffb347"))
            self.set_status("Generation complete (no audio)")

    def _on_generation_error(self, err):
        self.generate_btn.configure(state="normal", text="Generate Music")
        self.music_result.configure(text=f"Error: {err}", text_color=("#ff6b6b", "#ff6b6b"))
        self.set_status("Generation failed")

    def _on_play(self):
        if self._is_playing and not self._is_paused:
            pygame.mixer.music.pause()
            self._is_paused = True
            self.play_btn.configure(text="Resume")
        elif self._is_playing and self._is_paused:
            pygame.mixer.music.unpause()
            self._is_paused = False
            self.play_btn.configure(text="Pause")
        else:
            if self._music_path and os.path.exists(self._music_path):
                if self._music_path != getattr(self, '_current_music_path', None):
                    pygame.mixer.music.load(self._music_path)
                    self._current_music_path = self._music_path
                pygame.mixer.music.play()
                self.play_btn.configure(text="Pause")
                self._is_playing = True
                self._is_paused = False
                self.stop_btn.configure(state="normal")
            elif self._music_url:
                self.set_status("Downloading to play...")
                self.download_btn.configure(state="disabled", text="Downloading...")
                def run():
                    try:
                        response = requests.get(self._music_url, timeout=60)
                        response.raise_for_status()
                        timestamp = time.strftime("%Y%m%d_%H%M%S")
                        save_path = os.path.join(MUSIC_SAVE_DIR, f"music_{timestamp}.mp3")
                        with open(save_path, "wb") as f:
                            f.write(response.content)
                        self._music_path = save_path
                        self.after(0, lambda: self._on_music_downloaded_and_play(save_path))
                    except Exception as e:
                        self.after(0, lambda: self.set_status(f"Download failed: {e}"))
                        self.after(0, lambda: self.download_btn.configure(state="normal", text="Download"))
                threading.Thread(target=run, daemon=True).start()
            else:
                self.set_status("Please generate music first")

    def _on_stop(self):
        pygame.mixer.music.stop()
        self._is_playing = False
        self._is_paused = False
        self.play_btn.configure(text="Play", state="normal")
        self.stop_btn.configure(state="disabled")
        if hasattr(self, '_current_music_path'):
            del self._current_music_path

    def _on_download(self):
        if not self._music_url:
            self.set_status("No audio URL")
            return

        self.download_btn.configure(state="disabled", text="Downloading...")
        self.set_status("Downloading...")

        def run():
            try:
                response = requests.get(self._music_url, timeout=60)
                response.raise_for_status()
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                save_path = os.path.join(MUSIC_SAVE_DIR, f"music_{timestamp}.mp3")
                with open(save_path, "wb") as f:
                    f.write(response.content)
                self._music_path = save_path
                self.after(0, lambda: self._on_music_downloaded(save_path))
            except Exception as e:
                import traceback
                traceback.print_exc()
                self.after(0, lambda: self.set_status(f"Download failed: {e}"))
                self.after(0, lambda: self.download_btn.configure(state="normal", text="Download"))

        threading.Thread(target=run, daemon=True).start()

    def _on_music_downloaded(self, music_path):
        self.download_btn.configure(state="normal", text="Download")
        self.music_path_label.configure(text=f"Saved: {os.path.basename(music_path)}")
        self.play_btn.configure(state="normal")
        self.set_status("Download complete - click Play")

    def _on_music_downloaded_and_play(self, music_path):
        self.download_btn.configure(state="normal", text="Download")
        self.music_path_label.configure(text=f"Saved: {os.path.basename(music_path)}")
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.play()
        self.play_btn.configure(text="Pause")
        self.stop_btn.configure(state="normal")
        self._is_playing = True
        self._is_paused = False
        self._current_music_path = music_path
        self.set_status("Playing...")


def launch_gui():
    app = MusicCreatorGUI()
    app.mainloop()


if __name__ == "__main__":
    launch_gui()
