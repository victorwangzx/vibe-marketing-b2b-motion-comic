"""Read-only capability inventory; never installs or downloads."""
import importlib.util,json,os,shutil
from pathlib import Path
modules=['numpy','soundfile','PIL','kokoro','jieba','pypinyin']
model=Path(os.environ.get('KOKORO_LOCAL_MODEL_DIR','runtime/video-generation/models/kokoro-82m-current'))
print(json.dumps({'pythonModules':{m:bool(importlib.util.find_spec(m)) for m in modules},'executables':{m:shutil.which(m) for m in ['node','ffmpeg','ffprobe']},'kokoroModel':str(model),'modelFiles':{p:(model/p).exists() for p in ['config.json','kokoro-v1_0.pth','voices/zm_yunyang.pt']},'installsPerformed':False},indent=2))
