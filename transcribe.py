import json,sys,subprocess,numpy as np
from faster_whisper import WhisperModel
a=subprocess.run(["ffmpeg","-v","error","-i",sys.argv[1] if len(sys.argv)>1 else "vo.wav","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
a=np.frombuffer(a,np.float32)
m=WhisperModel("base",device="cpu",compute_type="int8",cpu_threads=2)
segs,_=m.transcribe(a,language="id",word_timestamps=True,vad_filter=False)
W=[]
for s in segs:
  for w in s.words: W.append([round(w.start,2),round(w.end,2),w.word.strip()])
json.dump(W,open(sys.argv[2] if len(sys.argv)>2 else "words.json","w"))
print(len(W))
