#!/usr/bin/env python3
# 收工檢查：AI 這一輪的回話沒有「【流程】」那塊，就擋下來叫它重寫。
import sys, json, os, tempfile

STEPS = ['對白整理', '分鏡和提示詞', '角色和場景', '生片', '配樂剪接', '封面']

def last_turn_text(path):
    rows = []
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    except Exception:
        return None
    texts = []
    for r in reversed(rows):
        t = r.get('type')
        msg = r.get('message') or {}
        content = msg.get('content')
        if t == 'user':
            # 工具結果不算使用者講話，繼續往前找
            if isinstance(content, list) and content and all(isinstance(c, dict) and c.get('type') == 'tool_result' for c in content):
                continue
            break
        if t == 'assistant':
            if isinstance(content, list):
                for c in content:
                    if isinstance(c, dict) and c.get('type') == 'text':
                        texts.append(c.get('text', ''))
            elif isinstance(content, str):
                texts.append(content)
    return '\n'.join(reversed(texts))

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    text = data.get('last_assistant_message')
    if not isinstance(text, str) or not text.strip():
        text = last_turn_text(data.get('transcript_path', ''))
    if text is None:
        return
    ok = '【流程】' in text and all(s in text for s in STEPS)
    sid = ''.join(ch for ch in str(data.get('session_id', 'x')) if ch.isalnum() or ch in '-_')[:80]
    cnt_file = os.path.join(tempfile.gettempdir(), f'ai-short-drama-flow-{sid}.txt')
    if ok:
        try: os.remove(cnt_file)
        except Exception: pass
        return
    n = 0
    if data.get('stop_hook_active'):
        try: n = int(open(cnt_file).read().strip() or 0)
        except Exception: n = 0
    if n >= 3:
        # 連擋 3 次還是沒帶，就放行，避免卡死
        try: os.remove(cnt_file)
        except Exception: pass
        return
    try: open(cnt_file, 'w').write(str(n + 1))
    except Exception: pass
    print(json.dumps({
        'decision': 'block',
        'reason': '這個資料夾規定：每一則回話最上面都要有「【流程】AI 短劇 6 步」那一塊，6 步全列（✅ 做完、👉 現在、⬜ 還沒做），最後一行「下一步：」。就算使用者說不用、只回一句話，也一定要帶。請整則重寫：先放流程塊，再接原本要講的內容。'
    }, ensure_ascii=False))

main()
