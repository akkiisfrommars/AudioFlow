import psutil
import time
import threading
import simpleaudio as sa
import numpy as np

# Configuration
CPU_THRESHOLD_HIGH = 80.0  # Percentage
CPU_THRESHOLD_LOW = 40.0   # Percentage
RAM_THRESHOLD_HIGH = 80.0  # Percentage
RAM_THRESHOLD_LOW = 40.0   # Percentage
ADJUSTMENT_STEP = 0.05     # How much to change playback speed by
MAX_SPEED = 2.0            # Maximum playback speed
MIN_SPEED = 0.5            # Minimum playback speed
MONITOR_INTERVAL = 1.0     # Seconds between system load checks

class AudioPlayer:
    def __init__(self, filename):
        self.filename = filename
        self.playback_speed = 1.0
        self.is_playing = False
        self.audio_data = None
        self.sample_rate = None
        self._load_audio()
        self.playback_thread = None
        self.stop_event = threading.Event()

    def _load_audio(self):
        try:
            # For simplicity, we'll use a placeholder for actual audio loading.
            # In a real application, you'd use a library like pydub or soundfile.
            # Here, we simulate loading by creating dummy data.
            print(f"Simulating loading audio from {self.filename}...")
            self.sample_rate = 44100
            duration = 5 # seconds
            frequency = 440 # Hz (A4 note)
            t = np.linspace(0., duration, int(self.sample_rate * duration))
            amplitude = np.iinfo(np.int16).max * 0.5
            self.audio_data = amplitude * np.sin(2. * np.pi * frequency * t)
            self.audio_data = self.audio_data.astype(np.int16)
            print("Audio loaded successfully (simulated).")
        except Exception as e:
            print(f"Error loading audio: {e}")
            self.audio_data = None
            self.sample_rate = None

    def _resample_audio(self, audio_buffer, current_sr, target_sr):
        # Simple nearest-neighbor resampling for demonstration.
        # A proper implementation would use interpolation (e.g., scipy.signal.resample).
        if current_sr == target_sr:
            return audio_buffer
        
        num_samples = len(audio_buffer)
        target_samples = int(num_samples * target_sr / current_sr)
        indices = np.linspace(0, num_samples - 1, target_samples, dtype=np.int32)
        return audio_buffer[indices]

    def play(self):
        if self.audio_data is None or self.sample_rate is None:
            print("Cannot play: audio data not loaded.")
            return

        if self.is_playing:
            print("Already playing.")
            return

        self.is_playing = True
        self.stop_event.clear()
        self.playback_thread = threading.Thread(target=self._playback_loop)
        self.playback_thread.start()
        print(f"Playback started at speed {self.playback_speed:.2f}.")

    def _playback_loop(self):
        try:
            # Use a copy to avoid modifying original data during resampling
            current_audio_data = self.audio_data.copy()
            current_sample_rate = self.sample_rate

            while self.is_playing and not self.stop_event.is_set():
                target_sample_rate = int(current_sample_rate * self.playback_speed)
                
                # Resample if speed has changed significantly
                if abs(self.playback_speed - 1.0) > 0.01: # Tolerance for floating point
                    resampled_audio = self._resample_audio(current_audio_data, current_sample_rate, target_sample_rate)
                else:
                    resampled_audio = current_audio_data

                play_obj = sa.play_buffer(resampled_audio, num_channels=1, bytes_per_sample=2, sample_rate=target_sample_rate)
                
                # Calculate duration to sleep based on original audio length and playback speed
                # This is a simplification. A more robust approach would manage playback timing more precisely.
                original_duration = len(current_audio_data) / current_sample_rate
                sleep_duration = original_duration / self.playback_speed

                # Wait for playback to finish or stop event
                play_obj.wait_done(timeout=sleep_duration)
                
                if self.stop_event.is_set():
                    break

        except Exception as e:
            print(f"Playback error: {e}")
        finally:
            self.is_playing = False
            print("Playback stopped.")

    def stop(self):
        if self.is_playing:
            self.stop_event.set()
            if self.playback_thread and self.playback_thread.is_alive():
                self.playback_thread.join()
            self.is_playing = False
            print("Playback stopped by user.")

    def adjust_speed(self, factor):
        new_speed = self.playback_speed * factor
        self.playback_speed = max(MIN_SPEED, min(MAX_SPEED, new_speed))
        print(f"Playback speed adjusted to {self.playback_speed:.2f}.")

class SystemMonitor:
    def __init__(self, player):
        self.player = player
        self.is_monitoring = False
        self.monitor_thread = None
        self.stop_event = threading.Event()

    def _get_system_load(self):
        cpu_percent = psutil.cpu_percent(interval=None)
        ram_percent = psutil.virtual_memory().percent
        return cpu_percent, ram_percent

    def _monitor_loop(self):
        while self.is_monitoring and not self.stop_event.is_set():
            cpu_load, ram_load = self._get_system_load()
            print(f"System Load: CPU={cpu_load:.1f}%, RAM={ram_load:.1f}%")

            current_speed = self.player.playback_speed
            speed_changed = False

            # Adjust speed based on CPU load
            if cpu_load > CPU_THRESHOLD_HIGH and current_speed < MAX_SPEED:
                self.player.adjust_speed(1.0 - ADJUSTMENT_STEP)
                speed_changed = True
            elif cpu_load < CPU_THRESHOLD_LOW and current_speed > MIN_SPEED:
                self.player.adjust_speed(1.0 + ADJUSTMENT_STEP)
                speed_changed = True

            # Adjust speed based on RAM load (can be combined or prioritized)
            if ram_load > RAM_THRESHOLD_HIGH and current_speed < MAX_SPEED:
                self.player.adjust_speed(1.0 - ADJUSTMENT_STEP)
                speed_changed = True
            elif ram_load < RAM_THRESHOLD_LOW and current_speed > MIN_SPEED:
                self.player.adjust_speed(1.0 + ADJUSTMENT_STEP)
                speed_changed = True

            if speed_changed:
                print(f"Speed adjusted to {self.player.playback_speed:.2f} due to system load.")

            time.sleep(MONITOR_INTERVAL)

    def start(self):
        if self.is_monitoring:
            print("System monitor is already running.")
            return

        self.is_monitoring = True
        self.stop_event.clear()
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.start()
        print("System monitor started.")

    def stop(self):
        if self.is_monitoring:
            self.stop_event.set()
            if self.monitor_thread and self.monitor_thread.is_alive():
                self.monitor_thread.join()
            self.is_monitoring = False
            print("System monitor stopped.")

def main():
    audio_file = "dummy_audio.wav" # Placeholder filename
    player = AudioPlayer(audio_file)
    monitor = SystemMonitor(player)

    try:
        player.play()
        monitor.start()

        print("Press Enter to stop playback and monitoring.")
        input()

    except KeyboardInterrupt:
        print("Interrupted by user.")
    finally:
        monitor.stop()
        player.stop()

if __name__ == "__main__":
    main()
