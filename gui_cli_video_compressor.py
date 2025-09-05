import cv2
import numpy as np
import os
import json
import sys
from pathlib import Path
from typing import List, Tuple, Dict
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import datetime

log_file = "compression_log.txt"

def log(message: str):
    with open(log_file, "a") as f:
        f.write(f"[{datetime.datetime.now()}] {message}\n")

def extract_frames(video_path: str, resize_to: Tuple[int, int] = (100, 100)) -> List[np.ndarray]:
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        # frame = cv2.resize(frame, resize_to)
        if resize_to is not None:
            frame = cv2.resize(frame, resize_to)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frames.append(frame)
    cap.release()
    return frames

def build_pixel_table(frames: List[np.ndarray]) -> Tuple[Dict[Tuple[int, int, int], int], Dict[int, Tuple[int, int, int]], List[List[int]], Tuple[int, int]]:
    pixel_to_id = {}
    id_to_pixel = {}
    frame_signatures = []
    next_id = 0
    height, width, _ = frames[0].shape

    for frame in frames:
        signature = []
        for row in frame:
            for pixel in row:
                key = tuple(pixel)
                if key not in pixel_to_id:
                    pixel_to_id[key] = next_id
                    id_to_pixel[next_id] = key
                    next_id += 1
                signature.append(pixel_to_id[key])
        frame_signatures.append(signature)
    return pixel_to_id, id_to_pixel, frame_signatures, (width, height)

def save_compressed_data(output_dir: Path, pixel_table: Dict[int, Tuple[int, int, int]], frame_signatures: List[List[int]], metadata: dict):
    output_dir.mkdir(parents=True, exist_ok=True)
    np.save(output_dir / "pixel_table.npy", pixel_table)
    for idx, sig in enumerate(frame_signatures):
        np.save(output_dir / f"signature_{idx:04d}.npy", sig)
    with open(output_dir / "metadata.json", "w") as f:
        json.dump(metadata, f)

# def compress_video_file(video_path: Path, dest_dir: Path, resize_to=(100, 100)):
def compress_video_file(video_path: Path, dest_dir: Path, resize_to: Tuple[int, int] = None):
    print(f"Processing {video_path.name}...")
    frames = extract_frames(video_path, resize_to)
    if not frames:
        print(f"[Warning] Skipped empty or unreadable video: {video_path.name}")
        return

    p2id, id2p, signatures, size = build_pixel_table(frames)
    output_dir = (dest_dir / video_path.stem).resolve()
    metadata = {
        "frame_size": size,
        "fps": 5,
        "frame_count": len(signatures),
        "source_filename": video_path.name
    }
    save_compressed_data(output_dir, id2p, signatures, metadata)
    log(f"Compressed {video_path.name} into {output_dir}")
    print(f"[OK] Compressed {video_path.name} into {output_dir}")

def list_compressed_videos(dest_dir: Path) -> List[str]:
    return [d.name for d in dest_dir.iterdir() if d.is_dir() and (d / "metadata.json").exists()]

def restore_video(video_folder: Path, output_path: Path):
    with open(video_folder / "metadata.json") as f:
        metadata = json.load(f)
    pixel_table = np.load(video_folder / "pixel_table.npy", allow_pickle=True).item()
    frame_size = metadata["frame_size"]
    frame_count = metadata["frame_count"]
    width, height = frame_size

    frames = []
    for i in range(frame_count):
        sig = np.load(video_folder / f"signature_{i:04d}.npy")
        frame_pixels = [pixel_table[idx] for idx in sig]
        frame = np.array(frame_pixels, dtype=np.uint8).reshape((height, width, 3))
        frames.append(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

    out = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*'mp4v'), metadata["fps"], (width, height))
    for frame in frames:
        out.write(frame)
    out.release()
    log(f"Restored video to {output_path}")
    print(f"[OK] Restored video saved to {output_path}")

def preview_video(video_folder: Path):
    with open(video_folder / "metadata.json") as f:
        metadata = json.load(f)
    pixel_table = np.load(video_folder / "pixel_table.npy", allow_pickle=True).item()
    frame_count = metadata["frame_count"]
    frame_size = metadata["frame_size"]
    width, height = frame_size

    for i in range(min(frame_count, 10)):
        sig = np.load(video_folder / f"signature_{i:04d}.npy")
        frame_pixels = [pixel_table[idx] for idx in sig]
        frame = np.array(frame_pixels, dtype=np.uint8).reshape((height, width, 3))
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        cv2.imshow("Preview", frame_bgr)
        cv2.waitKey(200)
    cv2.destroyAllWindows()

def delete_video(video_folder: Path):
    for file in video_folder.glob("*"):
        file.unlink()
    video_folder.rmdir()
    log(f"Deleted compressed video at {video_folder}")

def launch_gui():
    root = tk.Tk()
    keep_original_size = tk.BooleanVar(value=True)
    tk.Checkbutton(root, text="Conserver la taille originale", variable=keep_original_size).pack()
    root.title("Video Compressor Utility")
    root.geometry("600x500")

    source_folder = tk.StringVar()
    dest_folder = tk.StringVar()

    def browse_source():
        folder = filedialog.askdirectory()
        source_folder.set(folder)

    def browse_dest():
        folder = filedialog.askdirectory()
        dest_folder.set(folder)
        update_video_list()

    def compress_selected():
        src = Path(source_folder.get()).resolve()
        dest = Path(dest_folder.get()).resolve()
        videos = list(src.glob("*.mp4"))
        for video in videos:
            if keep_original_size.get():
                compress_video_file(video, dest)
            else:
                compress_video_file(video, dest, resize_to=(100, 100))  # ou une taille au choix
        update_video_list()


    def update_video_list():
        dest = Path(dest_folder.get()).resolve()
        video_list.delete(0, tk.END)
        for vid in list_compressed_videos(dest):
            video_list.insert(tk.END, vid)

    def restore_selected():
        selected = video_list.curselection()
        if not selected:
            messagebox.showwarning("No selection", "Please select a compressed video to restore.")
            return
        selected_video = video_list.get(selected[0])
        output_file = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4 files", "*.mp4")])
        if output_file:
            restore_video(Path(dest_folder.get()).resolve() / selected_video, Path(output_file))

    def preview_selected():
        selected = video_list.curselection()
        if not selected:
            messagebox.showwarning("No selection", "Please select a compressed video to preview.")
            return
        selected_video = video_list.get(selected[0])
        preview_video(Path(dest_folder.get()).resolve() / selected_video)

    def delete_selected():
        selected = video_list.curselection()
        if not selected:
            messagebox.showwarning("No selection", "Please select a compressed video to delete.")
            return
        selected_video = video_list.get(selected[0])
        if messagebox.askyesno("Confirm Delete", f"Delete compressed video '{selected_video}'?"):
            delete_video(Path(dest_folder.get()).resolve() / selected_video)
            update_video_list()

    tk.Label(root, text="Source Folder:").pack()
    tk.Entry(root, textvariable=source_folder, width=50).pack()
    tk.Button(root, text="Browse", command=browse_source).pack()

    tk.Label(root, text="Destination Folder:").pack()
    tk.Entry(root, textvariable=dest_folder, width=50).pack()
    tk.Button(root, text="Browse", command=browse_dest).pack()

    tk.Button(root, text="Compress Videos", command=compress_selected).pack(pady=10)

    tk.Label(root, text="Compressed Videos:").pack()
    video_list = tk.Listbox(root, height=10)
    video_list.pack(fill=tk.BOTH, expand=True)

    tk.Button(root, text="Preview Selected Video", command=preview_selected).pack(pady=5)
    tk.Button(root, text="Restore Selected Video", command=restore_selected).pack(pady=5)
    tk.Button(root, text="Delete Selected Video", command=delete_selected).pack(pady=5)

    root.mainloop()

def main(source_folder: str, destination_folder: str):
    src = Path(source_folder).resolve()
    dest = Path(destination_folder).resolve()
    if not src.exists() or not src.is_dir():
        print(f"[Error] Source folder not found: {src}")
        return
    dest.mkdir(parents=True, exist_ok=True)

    video_files = list(src.glob("*.mp4"))
    if not video_files:
        print(f"[Warning] No MP4 files found in {src}")
        return

    for video in video_files:
        compress_video_file(video, dest)

if __name__ == "__main__":
    if len(sys.argv) == 1:
        launch_gui()
    elif len(sys.argv) == 3:
        main(sys.argv[1], sys.argv[2])
    else:
        print("Usage: python video_compressor.py <source_folder> <destination_folder>")
        print("       python video_compressor.py  # for GUI mode")
