import os
import tempfile
from pathlib import Path

from moviepy.editor import VideoFileClip
import speech_recognition as sr
from pydub import AudioSegment, effects, silence


MIN_CHUNK_LENGTH_MS = 1200
MAX_CHUNK_LENGTH_MS = 15000
CHUNK_OVERLAP_MS = 350


def extract_audio_from_video(video_path: Path, output_dir: Path) -> Path:
    """
    Extract audio from video file and save as WAV.
    
    Args:
        video_path: Path to the video file
        output_dir: Directory to save the extracted audio
        
    Returns:
        Path to the extracted audio file
    """
    try:
        video = VideoFileClip(str(video_path))
        
        # Check if video has audio
        if video.audio is None:
            video.close()
            raise RuntimeError("The video file does not contain an audio track.")
        
        audio_path = output_dir / f"{video_path.stem}_audio.wav"
        video.audio.write_audiofile(
            str(audio_path),
            fps=16000,
            nbytes=2,
            codec="pcm_s16le",
            verbose=False,
            logger=None,
        )
        video.close()
        
        # Verify audio file was created
        if not audio_path.exists():
            raise RuntimeError("Audio file was not created after extraction.")
        
        return audio_path
    except Exception as e:
        raise RuntimeError(f"Failed to extract audio from video: {str(e)}")


def audio_to_text(audio_path: Path, language: str = "en-US") -> str:
    """
    Convert audio file to text using speech recognition.
    Handles longer audio files by splitting into chunks.
    
    Args:
        audio_path: Path to the audio file
        language: Language code for speech recognition (e.g., "en-US", "hi-IN")
        
    Returns:
        Transcribed text
    """
    recognizer = sr.Recognizer()
    
    try:
        audio = AudioSegment.from_wav(str(audio_path))
        audio = effects.normalize(audio.set_channels(1).set_frame_rate(16000))
        audio = audio.high_pass_filter(80).low_pass_filter(7600)

        silence_threshold = audio.dBFS - 16 if audio.dBFS != float("-inf") else -45
        chunks = silence.split_on_silence(
            audio,
            min_silence_len=450,
            silence_thresh=silence_threshold,
            keep_silence=250,
        )
        if not chunks:
            chunks = [
                audio[i:i + MAX_CHUNK_LENGTH_MS]
                for i in range(0, len(audio), MAX_CHUNK_LENGTH_MS - CHUNK_OVERLAP_MS)
            ]

        prepared_chunks = []
        current = AudioSegment.silent(duration=0, frame_rate=16000)
        for chunk in chunks:
            if len(chunk) < MIN_CHUNK_LENGTH_MS:
                current += chunk
                continue
            if len(current) + len(chunk) <= MAX_CHUNK_LENGTH_MS:
                current += chunk
            else:
                if len(current) >= MIN_CHUNK_LENGTH_MS:
                    prepared_chunks.append(current)
                current = chunk
        if len(current) >= MIN_CHUNK_LENGTH_MS:
            prepared_chunks.append(current)
        
        # Process each chunk
        full_text = []
        for i, chunk in enumerate(prepared_chunks):
            if i > 0:
                overlap = prepared_chunks[i - 1][-CHUNK_OVERLAP_MS:]
                chunk = overlap + chunk

            # Export chunk to temporary WAV file
            temp_path = audio_path.parent / f"temp_chunk_{i}.wav"
            chunk.export(str(temp_path), format="wav")
            
            try:
                with sr.AudioFile(str(temp_path)) as source:
                    audio_data = recognizer.record(source)
                
                # Try Google Web Speech API
                try:
                    text = recognizer.recognize_google(
                        audio_data,
                        language=language,
                        show_all=False,
                    )
                    if text and text.strip():
                        full_text.append(text.strip())
                except sr.UnknownValueError:
                    # Skip this chunk if it can't be understood
                    continue
                except sr.RequestError as e:
                    raise RuntimeError(f"Speech recognition service error: {str(e)}. Please check your internet connection.")
            finally:
                # Clean up temporary chunk file
                if temp_path.exists():
                    try:
                        temp_path.unlink()
                    except:
                        pass
        
        if not full_text:
            raise ValueError("Speech recognition could not understand any audio. The audio may be too quiet or unclear.")
        
        combined_text = " ".join(full_text)
        return combined_text
            
    except Exception as e:
        raise RuntimeError(f"Failed to convert audio to text: {str(e)}")


def process_video_to_text(video_path: Path, output_dir: Path, language: str = "en-US") -> tuple[str, Path]:
    """
    Complete pipeline: extract audio from video and convert to text.
    
    Args:
        video_path: Path to the video file
        output_dir: Directory to save temporary audio files
        language: Language code for speech recognition
        
    Returns:
        Tuple of (transcribed text, audio_file_path)
    """
    audio_path = None
    try:
        audio_path = extract_audio_from_video(video_path, output_dir)
        text = audio_to_text(audio_path, language)
        return text, audio_path
    finally:
        # Clean up audio file after processing
        if audio_path and audio_path.exists():
            try:
                audio_path.unlink()
            except:
                pass
