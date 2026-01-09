import os
import glob
import sys
import time
import datetime
import yt_dlp
from faster_whisper import WhisperModel
from tqdm import tqdm
from youtube_transcript_api import YouTubeTranscriptApi

# ==========================================
# UTILIDADES
# ==========================================

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def format_timestamp(seconds: float):
    return str(datetime.timedelta(seconds=int(seconds)))

def format_srt_timestamp(seconds: float):
    ms = int((seconds - int(seconds)) * 1000)
    base = str(datetime.timedelta(seconds=int(seconds)))
    parts = base.split(':')
    if len(parts) == 2:
        base = "00:" + base.zfill(5)
    elif len(parts) == 3:
        base = base.zfill(8)
    return f"{base},{ms:03d}"

def list_files(extensions):
    """Lista archivos en la carpeta actual que coincidan con las extensiones."""
    files = []
    for ext in extensions:
        files.extend(glob.glob(f"*{ext}"))
        files.extend(glob.glob(f"*{ext.upper()}"))
    return sorted(list(set(files)))

def select_file_prompt(extensions, file_type_name="archivo"):
    files = list_files(extensions)
    if not files:
        print(f"\nNo se encontraron {file_type_name}s en la carpeta actual.")
        path = input(f"Ingresa la ruta completa del {file_type_name}: ").strip()
        if os.path.exists(path):
            return path
        else:
            print("Archivo no encontrado.")
            return None

    print(f"\n{file_type_name.capitalize()}s disponibles:")
    for i, f in enumerate(files, 1):
        print(f"{i}. {f}")
    print(f"{len(files) + 1}. Ingresar ruta manual")
    
    choice = input("\nSelecciona una opción: ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(files):
            return files[idx]
        elif idx == len(files):
            path = input(f"Ingresa la ruta completa del {file_type_name}: ").strip()
            if os.path.exists(path):
                return path
            else:
                print("Archivo no encontrado.")
                return None
    return None

# ==========================================
# FUNCIONES PRINCIPALES
# ==========================================

def extract_video_id(url: str) -> str:
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    if "shorts/" in url:
        return url.split("shorts/")[1].split("?")[0]
    return url

def try_get_subtitles(video_id: str):
    try:
        transcripts = YouTubeTranscriptApi.get_transcript(video_id, languages=['es', 'es-419'])
        txt_output = ""
        srt_output = ""
        for i, x in enumerate(transcripts, start=1):
            start = x['start']
            duration = x['duration']
            end = start + duration
            text = x['text'].replace('\n', ' ')
            txt_output += f"[{format_timestamp(start)} -> {format_timestamp(end)}] {text}\n"
            srt_output += f"{i}\n{format_srt_timestamp(start)} --> {format_srt_timestamp(end)}\n{text}\n\n"
        return txt_output, srt_output
    except Exception:
        return None, None

def download_video(url: str, output="video.mp4"):
    print("\n[ Descargando video completo en MP4 ]")
    ydl_opts = {
        'format': 'mp4/bestvideo+bestaudio',
        'outtmpl': output,
        'ignoreerrors': True,
        'merge_output_format': 'mp4',
        'quiet': False, # Mostramos progreso de yt-dlp
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return output

def extract_audio(video_file: str, audio_file="audio.mp3"):
    print("\n[ Extrayendo audio con FFmpeg ]")
    cmd = f'ffmpeg -y -i "{video_file}" -vn -acodec mp3 -ab 192k "{audio_file}" -loglevel error -stats'
    os.system(cmd)
    return audio_file

def get_audio_duration(filepath: str):
    """Obtiene la duración aproximada del audio en segundos para la barra de progreso."""
    try:
        # Intentamos usar ffmpeg para sacar duración rápida si está disponible, o yt-dlp, o una estimación simple
        # Para no añadir mas dependencias (ffprobe), usaremos una aproximación o simplemente tqdm sin total si falla.
        # Una forma rápida sin librerías extrañas es leer el header si es wav, pero mp3 es complejo.
        # Fallback: usaremos leída completa si es rápido, o invocamos ffprobe via os.
        # Dado que ya usamos ffmpeg, usaremos ffprobe.
        import subprocess
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filepath],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        return float(result.stdout)
    except:
        return None

def transcribe_audio_with_progress(filepath: str, device="cpu", compute_type="int8"):
    """
    Transcribe usando Faster-Whisper con barra de progreso.
    """
    print(f"\n[ Cargando modelo Faster-Whisper (large-v3) en {device}... ]")
    try:
        # Ajustamos device para faster-whisper
        # faster-whisper usa device="cpu" o "cuda"
        model = WhisperModel("large-v3", device=device, compute_type=compute_type)
    except Exception as e:
        print(f"Error cargando modelo: {e}")
        return []

    print("Calculando duración del audio...")
    duration = get_audio_duration(filepath)
    
    print(f"Transcribiendo audio ({'duración desconocida' if not duration else f'{duration:.2f}s'})...")
    
    segments_generator, info = model.transcribe(
        filepath, 
        beam_size=5, 
        language="es",
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500)
    )
    
    # Recolectamos segmentos e iteramos la barra
    segments = []
    
    if duration:
        pbar = tqdm(total=duration, unit="s", desc="Progreso")
    else:
        pbar = tqdm(unit="s", desc="Progreso (segundos procesados)")
        
    last_end = 0
    
    for segment in segments_generator:
        segments.append(segment)
        current_end = segment.end
        pbar.update(current_end - last_end)
        last_end = current_end
        
    pbar.close()
    return segments

def save_transcription(segments):
    print("\n[ Guardando archivos... ]")
    # Nota: faster-whisper segmentos son objetos, no dicts
    
    # TXT
    with open("transcripcion.txt", "w", encoding="utf-8") as f:
        for segment in segments:
            start = format_timestamp(segment.start)
            end = format_timestamp(segment.end)
            text = segment.text.strip()
            f.write(f"[{start} -> {end}] {text}\n")
    
    # SRT
    with open("subtitulos.srt", "w", encoding="utf-8") as f:
        for i, segment in enumerate(segments, start=1):
            start = format_srt_timestamp(segment.start)
            end = format_srt_timestamp(segment.end)
            text = segment.text.strip()
            f.write(f"{i}\n{start} --> {end}\n{text}\n\n")
            
    print("-> Guardado: transcripcion.txt")
    print("-> Guardado: subtitulos.srt")

# ==========================================
# MENÚ PRINCIPAL
# ==========================================

def main():
    clear_screen()
    print("=== TRANSCRIPTOR FASTER-WHISPER ===")
    
    # 1. Configuración de Hardware
    print("\n--- Configuración de Hardware ---")
    print("1. Gráficos Integrados (CPU Only) - [Recomendado para tu Ryzen]")
    print("2. Gráficos Dedicados (NVIDIA CUDA)")
    gpu_choice = input("Selecciona tu hardware (1 o 2): ").strip()
    
    device = "cpu"
    compute_type = "int8" # Default optimizado para CPU
    
    if gpu_choice == "2":
        device = "cuda"
        # Si es GPU, podemos usar float16 para más precisión si la tarjeta es moderna, o int8_float16
        print("Usando modo CUDA (GPU).")
        compute_type = "float16" # O int8_float16
    else:
        print("Usando modo CPU optimizado (int8).")
    
    while True:
        print("\n--- MENÚ PRINCIPAL ---")
        print("1. Procesar enlace de YouTube (Video -> Audio -> Texto)")
        print("2. Procesar Video Local (MP4/MKV -> Audio -> Texto)")
        print("3. Procesar Audio Local (MP3/WAV -> Texto)")
        print("4. Salir")
        
        opcion = input("\nElige una opción: ").strip()
        
        if opcion == "1":
            url = input("\nPega el enlace del video de YouTube: ").strip()
            video_id = extract_video_id(url)
            
            print("Buscando subtítulos existentes...")
            sub_txt, sub_srt = try_get_subtitles(video_id)
            if sub_txt:
                print("¡Subtítulos encontrados en YouTube!")
                with open("transcripcion.txt", "w", encoding="utf-8") as f:
                    f.write(sub_txt)
                if sub_srt:
                    with open("subtitulos.srt", "w", encoding="utf-8") as f:
                        f.write(sub_srt)
                print("Archivos guardados.")
                continue
            
            print("No hay subtítulos. Iniciando descarga...")
            video_path = download_video(url, "video.mp4")
            audio_path = extract_audio(video_path, "audio.mp3")
            segments = transcribe_audio_with_progress(audio_path, device, compute_type)
            save_transcription(segments)
            
        elif opcion == "2":
            video_path = select_file_prompt(['.mp4', '.mkv', '.avi', '.mov', '.webm'], "video")
            if video_path:
                audio_path = extract_audio(video_path, "audio.mp3")
                segments = transcribe_audio_with_progress(audio_path, device, compute_type)
                save_transcription(segments)
                
        elif opcion == "3":
            audio_path = select_file_prompt(['.mp3', '.wav', '.m4a', '.flac', '.ogg'], "audio")
            if audio_path:
                segments = transcribe_audio_with_progress(audio_path, device, compute_type)
                save_transcription(segments)
                
        elif opcion == "4":
            print("Saliendo...")
            break
        else:
            print("Opción no válida.")
        
        input("\nPresiona Enter para continuar...")
        clear_screen()

if __name__ == "__main__":
    main()
