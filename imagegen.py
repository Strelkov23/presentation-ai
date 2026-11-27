"""Optional offline diffusion backend. Only an explicitly configured local model is accepted."""
import base64, importlib.util, io, os, secrets
from pathlib import Path

PIPE = None
PIPE_PATH = None
FORMATS = {'landscape': (768, 512), 'square': (512, 512), 'portrait': (512, 768)}


def model_dir():
    value = os.environ.get('PRESENTATION_IMAGE_MODEL', '').strip()
    if not value:
        return None
    p = Path(value).expanduser().resolve()
    return p if p.is_dir() and (p / 'model_index.json').is_file() else None


def status():
    configured = model_dir() is not None
    missing = [m for m in ('torch', 'diffusers', 'transformers', 'PIL', 'safetensors') if importlib.util.find_spec(m) is None]
    return {'ready': configured and not missing, 'configured': configured, 'missing': missing,
            'loaded': PIPE is not None and PIPE_PATH == model_dir()}


def get_pipeline():
    global PIPE, PIPE_PATH
    path = model_dir()
    if path is None:
        raise OSError('Укажите локальную папку модели в PRESENTATION_IMAGE_MODEL')
    if PIPE is not None and PIPE_PATH == path:
        return PIPE
    # Must be set before importing Hugging Face libraries. Never download weights on demand.
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    try:
        import torch
        from diffusers import DiffusionPipeline
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        dtype = torch.float16 if device == 'cuda' else torch.float32
        pipe = DiffusionPipeline.from_pretrained(str(path), local_files_only=True,
                                                use_safetensors=True, torch_dtype=dtype)
        pipe.to(device)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        raise OSError('Не удалось загрузить локальную модель изображений. Проверьте зависимости, веса и память.') from exc
    PIPE, PIPE_PATH = (pipe, device), path
    return PIPE


def generate(data):
    if not isinstance(data, dict):
        raise ValueError('Ожидается объект JSON')
    prompt = data.get('prompt')
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 800:
        raise ValueError('Описание должно содержать от 1 до 800 символов')
    shape = data.get('shape', 'landscape')
    if not isinstance(shape, str) or shape not in FORMATS:
        raise ValueError('Неизвестный формат изображения')
    steps = data.get('steps', 20)
    if type(steps) is not int or steps not in (15, 20, 30):
        raise ValueError('Допустимо 15, 20 или 30 шагов')
    seed = data.get('seed')
    if seed is None:
        seed = secrets.randbelow(2**32)
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError('Seed должен быть целым числом от 0 до 4294967295')
    pipe, device = get_pipeline()
    try:
        import torch
        width, height = FORMATS[shape]
        result = pipe(prompt=prompt.strip(), width=width, height=height,
                      num_inference_steps=steps, generator=torch.Generator(device=device).manual_seed(seed))
        if getattr(result, 'nsfw_content_detected', None) and any(result.nsfw_content_detected):
            raise ValueError('Модель отклонила изображение')
        im = result.images[0].convert('RGB')
        im.thumbnail((1400, 1400))
        buf = io.BytesIO()
        im.save(buf, format='JPEG', quality=85, optimize=True)
        encoded = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
        if len(encoded) > 1_000_000:
            raise ValueError('Изображение превышает лимит редактора')
        return {'image': encoded, 'width': im.width, 'height': im.height, 'seed': seed,
                'credit': 'Синтетическая иллюстрация · локальная модель'}
    except (RuntimeError, OSError, ImportError) as exc:
        raise OSError('Генерация не удалась. Проверьте локальную модель и доступную память.') from exc
