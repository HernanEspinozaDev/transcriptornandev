# Transcriptor Nandev 🎙️

Herramienta profesional de transcripción automatizada basada en **Faster-Whisper**. Diseñada para procesar videos de YouTube, archivos de video locales y archivos de audio con alta precisión y optimización de hardware.

Desarrollado con ❤️ por **[HernanEspinozaDev](https://github.com/HernanEspinozaDev)**.

## 🚀 Características Principales

*   **Motor Faster-Whisper**: Implementación optimizada de OpenAI Whisper (hasta 4x más rápido) utilizando CTranslate2.
*   **Gestión de Hardware Inteligente**: Soporte nativo para CPU (optimización INT8) y compatibilidad con GPU/CUDA para aceleración extrema.
*   **Descargas Robustas**: Integración con `yt-dlp` para evitar problemas de fragmentación (DASH) en YouTube, asegurando descargas completas de video/audio.
*   **Salida Dual**: Genera automáticamente:
    *   `transcripcion.txt`: Texto con marcas de tiempo legibles `[HH:MM:SS -> HH:MM:SS]`.
    *   `subtitulos.srt`: Archivo de subtítulos estándar listo para reproductores de video o YouTube.
*   **Interfaz Interactiva**: Menú de consola amigable para seleccionar fuentes y configuración.

## 📋 Requisitos Previos

*   **Python 3.8+**
*   **FFmpeg**: Necesario para la extracción y conversión de audio.
    *   Linux: `sudo apt install ffmpeg`
    *   Windows: Instalar y agregar al PATH.

## 🛠️ Instalación

1.  **Clonar el repositorio**:
    ```bash
    git clone https://github.com/HernanEspinozaDev/transcriptornandev.git
    cd transcriptornandev
    ```

2.  **Crear un entorno virtual (Recomendado)**:
    ```bash
    python3 -m venv transcriptor-env
    source transcriptor-env/bin/activate  # En Windows: transcriptor-env\Scripts\activate
    ```

3.  **Instalar dependencias**:
    ```bash
    pip install -r requirements.txt
    ```

## 💻 Uso

Ejecuta el script principal:

```bash
python3 transcriptor.py
```

### Menú Interactivo
El programa te guiará a través de las siguientes opciones:

1.  **Configuración de Hardware**:
    *   *Opción 1*: **Gráficos Integrados (CPU Only)**. Ideal para portátiles (ej. Ryzen serie U). Usa cuantización `int8` para reducir uso de RAM.
    *   *Opción 2*: **Gráficos Dedicados (NVIDIA CUDA)**. Para PCs con tarjeta gráfica dedicada.

2.  **Flujo de Trabajo**:
    *   **1. Procesar enlace de YouTube**: Descarga el video completo (MP4), extrae el audio y lo transcribe. Si el video ya tiene subtítulos manuales, los descarga directamente.
    *   **2. Procesar Video Local**: Busca archivos `.mp4`, `.mkv`, etc. en la carpeta, extrae el audio y transcribe.
    *   **3. Procesar Audio Local**: Transcribe directamente archivos `.mp3`, `.wav`, `.m4a`.

### Archivos Generados
Al finalizar, encontrarás en la carpeta `generados/` (o raíz):
*   📄 `transcripcion.txt`: Transcripción completa con tiempos.
*   🎞️ `subtitulos.srt`: Archivo de subtítulos compatible.

## 🤝 Autor

**Hernán Espinoza**
*   GitHub: [@HernanEspinozaDev](https://github.com/HernanEspinozaDev)

---
*Este proyecto es de código abierto. ¡Siéntete libre de contribuir!*
