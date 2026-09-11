#To enable AVS speech system without hoaulting other parts of the system.Threading is used 
#with subprocess used to implicitly hand over speech to the linux OS 
#This is a concurrency approach that is okay for now but should be scaled to use Parallelism with multiprocessing as project grows

import subprocess
import threading
import time 

class Speech:
    def __init__(self, labels, volume=200, speed =180, speech_interval=1.0):

        self.labels = labels 
        self.volume = str(volume)
        self.speed = str(speed)
        self.speech_interval = speech_interval

        self._tts_lock = threading.Lock() #to avoid race conditions
        self._is_speaking = False
        self._last_spoken_time = 0
        self._espeak_process = None  # Track the current espeak subprocess

        # for better TTS pronunciation
    def _clean_label(self, label_str):
        label_str = label_str.replace('_', ' ')
        cleaned_chars = []
        for char in label_str:
                if char.isalnum() or char.isspace():
                    cleaned_chars.append(char)
        cleaned_str = "".join(cleaned_chars)

        return cleaned_str

    def _speak_current_detections(self, detections):
        #Speak current detections with counts, e.g., '3 chairs, bed and person  
        try:
            if detections is not None and detections.cls is not None:
                # Count occurrences of each label
                label_counts = {}
                for i in range(len(detections.cls)):
                    cls = int(detections.cls[i].item())
                    raw_label = self.labels[cls]
                    cleaned_label = self._clean_label(raw_label)
                    label_counts[cleaned_label] = label_counts.get(cleaned_label, 0) + 1
        
                if label_counts:
                    # Create detailed announcement with counts
                    announced_items  = []
        
                    for label, count in label_counts.items():
                        if count == 1:
                            announced_items.append(label)
                        else:
                            announced_items.append(f"{count} {label}s")
        
                    # Format the final announcement
                    if len(announced_items ) == 1:
                        tts_text = announced_items [0]
                    elif len(announced_items ) == 2:
                        tts_text = f"{announced_items [0]} and {announced_items [1]}"
                    else:
                        # For 3 or more items: "item1, item2, item3 and item4"
                        tts_text = ", ".join(announced_items [:-1]) + f" and {announced_items [-1]}"
        
                    # Speak using espeak via subprocess (blocking call for synchronization)
                    self._espeak_process = subprocess.run(
                        ['espeak', '-s', self.speed, '-a', self.volume, tts_text],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                    self._last_spoken_time = time.time()
        
        finally:
            with self._tts_lock:
                self._is_speaking = False

    def speak(self, detections):
        current_time = time.time()

        # checks outside of thread to avoid creating short lived threads and wastinf cpu cycles
        # don't speak if it spoke too recently
        if current_time - self._last_spoken_time < self.speech_interval:
                return
        
        # don't speak if currently speaking (overlap)
        with self._tts_lock:
            if self._is_speaking:
                return
            self._is_speaking = True

        #Launch TTS in separate thread to avoid blocking main loop
        tts_thread = threading.Thread(target=self._speak_current_detections, args=(detections,), daemon=True)
        tts_thread.start()

    # determine state of speech system
    @property
    def is_speaking(self):
            return self._is_speaking

        





