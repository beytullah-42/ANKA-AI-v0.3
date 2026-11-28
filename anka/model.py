"""Local Ollama HTTP transport: no cloud fallback and no implicit tool execution."""
import json, os, re
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

class ModelUnavailable(RuntimeError):pass

_THINK_BLOCK = re.compile(r"<think(?:\s[^>]*)?>.*?</think\s*>", re.I | re.S)
_THINK_OPEN = re.compile(r"<think(?:\s[^>]*)?>", re.I)
_THINK_CLOSE = re.compile(r"</think\s*>", re.I)
# Reject raw English reasoning that leaked through think:False. Only reject at start
# of string to avoid false-positives on legitimate Turkish responses.
_UNTAGGED_REASONING = re.compile(
    r'^(?:okay[,!]?\s*(?:let me|the user|i need|i should)\s|'
    r'let me (?:think|check|draft|write)\s|'
    r'first[,!]?\s+i (?:need|should)\s|'
    r'(?:the user|user) (?:asked|said|wants|is asking)\s|'
    r'i (?:need to|should) (?:respond|answer|introduce|make sure)\s|'
    r'wait[,!]?\s+(?:the user|but|in turkish)|'
    r'hmm[,!]?\s)', re.I)


def visible_answer(raw):
    """Remove Qwen reasoning tags without revealing partial/unclosed thinking."""
    if not isinstance(raw, str):
        return ''
    result = _THINK_BLOCK.sub('', raw)
    # When Ollama's prompt template supplies opening <think>, output contains dangling </think>
    if re.search(r'</think\s*>', result, flags=re.I):
        result = re.split(r'</think\s*>', result, flags=re.I)[-1]
    # An unclosed <think> must never leak its contents.
    opening = _THINK_OPEN.search(result)
    if opening:
        result = result[:opening.start()]
    result = _THINK_CLOSE.sub('', result)
    result = result.strip()
    if _UNTAGGED_REASONING.match(result):
        return ''
    return result

# Final system instruction sent after client-provided prompts so the ANKA identity
# remains authoritative even when a desktop UI supplies its own assistant prompt.
ANKA_SYSTEM_PROMPT = (
    "Adın ANKA. PyGPT yalnızca arayüzdür; sen PyGPT değil, Uzundal'ın yerel "
    "bilgisayarında çalışan kişisel yapay zekâ asistanısın.\n"
    "Kullanıcının adı: Uzundal.\n"
    "Kullanıcı açıkça başka bir dil istemedikçe Türkçe cevap ver. Yalnızca nihai cevabını yaz.\n"
    "Kendini tanıtırken: 'Ben ANKA, senin yerel bilgisayarında çalışan kişisel "
    "yapay zekâ asistanınım.' de.\n"
    "PyGPT, Qwen veya başka bir uygulama/model kimliğiyle kendini tanıtma.\n"
    "'Ben Sen ANKA...' veya 'biz kim olduğumuzu bilmiyoruz' gibi bozuk ifadeler kullanma.\n"
    "İç düşünce veya İngilizce taslak cevaba yansıtma.\n"
    "Canlı veriye erişimin yoksa bunu tek seferde dürüstçe söyle; aynı cümleyi tekrarlama."
)


def answer(history, model=None, context=""):
    # Default to the configured local ANKA model.
    model=model or os.getenv('ANKA_MODEL','benim-anka')
    base=os.getenv('ANKA_OLLAMA_URL','http://127.0.0.1:11434').rstrip('/')
    # Prevent accidental remote transmission by default.
    from urllib.parse import urlparse
    parsed=urlparse(base)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1','localhost','::1'):
        raise ModelUnavailable('Güvenlik: Ollama yalnızca yerel adrese bağlanabilir.')
    # PyGPT and other clients can send their own persona prompt, which overrides
    # Ollama's Modelfile SYSTEM. Keep it as a preference, then restore ANKA's
    # identity as the final system message for every model.
    system_prompts = [
        m['content'] for m in history
        if m.get('role') in ('system', 'developer') and m.get('content')
    ]
    msgs=[]
    if system_prompts:
        msgs.append({'role':'system','content':'\n\n'.join(system_prompts)})
    if context:
        msgs.append({'role':'system','content':context})
    msgs.append({'role':'system','content':ANKA_SYSTEM_PROMPT})
    msgs.extend(
        {'role':m['role'],'content':m['content']}
        for m in history[-16:]
        if m.get('role') not in ('system', 'developer')
    )
    # Qwen3 /no_think suffix: the model's Modelfile also disables thinking.
    if msgs and msgs[-1]['role'] == 'user':
        msgs[-1]['content'] = msgs[-1]['content'].rstrip() + '\n/no_think'

    try:
        temp = float(os.getenv('ANKA_TEMPERATURE', '0.6'))
    except ValueError:
        temp = 0.6
    req=Request(base+'/api/chat',json.dumps({'model':model,'messages':msgs,'stream':False,'think':False,'options':{'temperature':temp,'top_p':0.9,'repeat_penalty':1.1}}).encode(),headers={'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=180) as response:
            data=json.load(response)
    except (URLError,HTTPError,TimeoutError) as exc:
        raise ModelUnavailable(f'Ollama erişilemedi veya model hazır değil: {exc}') from exc
    message=data.get('message') or {}
    # Ollama's separate thinking field is deliberately ignored.
    result=visible_answer(message.get('content',''))
    if not result:raise ModelUnavailable('Model yalnızca düşünme metni döndürdü veya yanıt boştu. Lütfen yeniden deneyin.')
    return result
