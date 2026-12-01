# -*- coding: utf-8 -*-
"""이슈 #70~#85 반영 — v2.9

  python apply_issues_v29.py            # 미리보기
  python apply_issues_v29.py --write    # 반영

#83 전투 대사 잘림 — v2.4 줄바꿈 버그의 잔재.
    v2.7 에서 줄바꿈 도구가 인라인 코드([7d]이름·[7e]기체명·[7f]무기명)의
    실제 폭을 세도록 고쳤지만, **이미 잘못 감겨 있던 데이터는 다시 감지 않았다.**
    한글 기준(첫 줄 8칸 / 이후 14칸)으로 넘치는 줄을 다시 감는다.
#73 44화 츠쿠모 대사가 두 번 반복 — 게임이 아니라 번역이 앞 대사를 복사해 놓았다.
    원문 t361 은 忘れるな・・・正義を信じる心を・・・ 로 전혀 다른 대사다.
#74 등 따옴표 — 번역에 cp932 에 없는 프라임(′)이 섞여 있었다.
#70 오리지날 → 오리지널,  그 밖에 36~51화 말투·오타.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
XLSX = os.path.join(HERE, 'srwj_matched_all_0625.xlsx')
BATTLE = os.path.join(ROOT, '2. 전투대사패치', 'battle_dialogue.json')
TRANS = os.path.join(ROOT, '3. SJIS추출', 'translations.json')
WRITE = '--write' in sys.argv
log = []
def L(i, w, b, a, y=''): log.append((i, w, b, a, y))

# ══════════════════════════════════════════════════════════════════
#  A. 전투 대사 다시 감기 (#83)
# ══════════════════════════════════════════════════════════════════
MARK = re.compile(r'\[([0-9a-f]{2})\]')
CODE = {'7d': 3, '7e': 8, '7f': 10, '80': 6}
VAR = {'①':3,'②':3,'③':3,'④':7,'⑤':6,'⑥':6}
TAIL = '！!?？、，,。.・ \u3000'
FIRST, REST, MAXL = 8, 14, 3
FIRST2 = 11   # 실제 한계: 대사창 15칸 - 화자명(최대 4)
INF = float('inf')

def bw(s):
    s = MARK.sub(lambda m: 'x'*CODE.get(m.group(1), 4), s or '')
    s = s.replace('…', '・・・').replace('...', '・・・')
    return sum(VAR.get(c, 1) for c in s)

def alone(l):
    return bool(MARK.search(l)) and not MARK.sub('', l).strip().strip(TAIL)

def plan(toks, budgets):
    m, n = len(toks), len(budgets)
    pre = [0]
    for t in toks: pre.append(pre[-1] + bw(t))
    dp = [[INF]*(n+1) for _ in range(m+1)]; bk = [[None]*(n+1) for _ in range(m+1)]
    dp[0][0] = 0
    for i in range(m):
        for li in range(n):
            if dp[i][li] == INF: continue
            for j in range(i+1, m+1):
                wd = pre[j]-pre[i] + (j-i-1)
                if wd > budgets[li]: break
                c = (budgets[li]-wd)**2 * (2 if li == 0 else 1)
                if dp[i][li]+c < dp[j][li+1]:
                    dp[j][li+1] = dp[i][li]+c; bk[j][li+1] = i
    if dp[m][n] == INF: return None
    out, j, li = [], m, n
    while li > 0:
        i = bk[j][li]; out.append(' '.join(toks[i:j])); j, li = i, li-1
    return out[::-1]

def rewrap(ko, first=None):
    first = FIRST if first is None else first
    lines = [l for l in ko.split('\n') if l.strip()]
    solo = [l for l in lines if alone(l)]
    body = [l for l in lines if not alone(l)]
    lead = bool(lines) and alone(lines[0])
    toks = [t for l in body for t in l.replace('\u3000', ' ').split(' ') if t]
    if not toks: return None
    for k in range(1, MAXL - len(solo) + 1):
        budgets = ([REST]*k) if lead else ([first] + [REST]*(k-1))
        r = plan(toks, budgets)
        if r: return '\n'.join((solo + r) if lead else (r + solo))
    return None

# 인라인 코드가 들어가 실행 중 넘치는 항목만 다시 감는다
def needs_rewrap(ko):
    if not MARK.search(ko): return False
    return any(bw(l) > (FIRST if k == 0 else REST) for k, l in enumerate(ko.split('\n')))

# ══════════════════════════════════════════════════════════════════
#  B. 카티아 말투 — 원문이 평어인 턴을 반말로 (화자ID 0x28, 44화~최종화)
# ══════════════════════════════════════════════════════════════════
KATIA_ROWS = [26638, 26873, 26993, 27221, 27223, 28288, 29176, 29220, 29417, 29843,
              30006, 30204, 30262, 31338, 31467, 31729, 31887, 32229, 32245, 32247,
              26216, 26829, 30260, 30268, 30272, 31271, 31298, 31318, 31320, 31397,
              31488, 32235, 32237, 32241, 32243, 32253, 32490, 32496, 32567,
              32934, 32989, 33038, 33204, 33225, 33341, 33381, 33699, 33905, 33934]
# 下さい(한자) 가 있는 R31305·31497·31531, お前 를 쓰는 R32619 는 제외
BANMAL = [
    ('이예요', '이야'), ('예요', '야'), ('이에요', '이야'), ('에요', '야'),
    ('아니에요', '아니야'), ('거예요', '거야'), ('거에요', '거야'),
    ('죄송해요', '미안해'), ('알겠어요', '알았어'), ('알겠습니다', '알았어'),
    ('주세요', '줘'), ('하세요', '해'), ('보세요', '봐'), ('가세요', '가'),
    ('오세요', '와'), ('계세요', '있어'), ('드세요', '먹어'),
    ('잖아요', '잖아'), ('거든요', '거든'), ('는데요', '는데'), ('던데요', '던데'),
    ('군요', '군'), ('네요', '네'), ('나요', '니'), ('대요', '대'),
    ('말이에요', '말이야'), ('같아요', '같아'),
    ('했어요', '했어'), ('있어요', '있어'), ('없어요', '없어'), ('왔어요', '왔어'),
    ('해요', '해'), ('돼요', '돼'), ('와요', '와'), ('가요', '가'),
    ('죠', '지'), ('요!', '!'), ('요?', '?'), ('요...', '...'), ('요', ''),
    ('저희', '우리'), ('저도', '나도'), ('저는', '난'), ('저를', '날'),
    ('제 ', '내 '), ('저,', '나,'), ('저.', '나.'), ('아뇨', '아니'),
    ('① 씨', '①'), ('①씨', '①'), ('② 씨', '②'), ('②씨', '②'),
    ('알겠습니다', '알았어'), ('놓쳐습니다', '놓쳤어'),
    ('없습니다', '없어'), ('것뿐이었습니다', '것뿐이었어'),
]
def to_banmal(s):
    out = []
    for line in s.split('\n'):
        for a, b in BANMAL:
            if a in ('요', '죠'):      # 어미 자리에서만
                line = re.sub(re.escape(a) + r'(?=[!?.…\s]|$)', b, line)
            else:
                line = line.replace(a, b)
        out.append(line)
    return '\n'.join(out)

# ══════════════════════════════════════════════════════════════════
#  C. 시나리오 개별 수정
# ══════════════════════════════════════════════════════════════════
SC = [
 (27449, '아키토 군, 자네와 함께\n게키강가를 볼 수 없게 됐군.\n유감이야...',
         '잊지 마라...\n정의를 믿는 마음을...', '#73',
  '원문 t361 은 忘れるな・・・正義を信じる心を・・・ — 앞 대사(t359)를 복사해 놓아 같은 말이 두 번 나왔다'),
 # 따옴표 — cp932 에 없는 프라임(′)
 (25823, '′치사하다′', '‘치사하다’', '#74', 'U+2032 프라임은 cp932 에 없어 화면에서 깨진다'),
 (27145, '′특사 환영', '‘특사 환영', '#74', ''),
 (27145, '특별 상영회‘라니', '특별 상영회’라니', '#74', '닫는 자리에 여는 따옴표가 있었다'),
 (27508, '′게키강 파이트′', '‘게키강 파이트’', '#74', ''),
 (22265, 'Yes, Ma‘am!', 'Yes, Ma’am!', '#74', "Ma'am 의 아포스트로피가 여는 따옴표로 바뀌어 있었다"),
 # 개별
 (26311, '그 녀석이 여기 나타난', '그 녀석이 여기에 나타난', '#71', '조사'),
 (27219, '진짜 명작이예요!', '진짜 명작이야!', '#74', "'이예요' 는 '이에요' 가 맞고, 카티아는 토우야에게 반말"),
 (27990, '⑤\n아직 처리 못', '⑤는\n아직 처리 못', '#77', '기체명 변수 뒤 조사 누락 (원문 ⑤の始末)'),
 (31536, '그, 구＝랜든 님!?', '구, 구＝랜든 님!?', '#84', '원문 グ、グ＝ランドン様！？ — ク 가 아니라 グ 를 더듬는다'),
 (31320, '것뿐이었습니다', '것뿐이었어', '#85', '카티아 — 원문 地球に送り出すことだけ (평어)'),
 (26819, '이블우우우!', '이브으으을!', '#72', '원문 エビルゥゥゥッ！ — 이름 "이블"을 늘인 소리'),
 (26997, '잘 살펴봐 줘, 브렌', '잘 살펴봐 줘, 브레인', '#72', '다른 곳은 모두 "브레인"'),
 (27514, '괜찮을는지', '괜찮을지', '#76', '어법'),
 (27675, '상관없어, 그냥 쏴!', '상관없어요, 그냥 쏴요!', '#76', '원문 かまいません、発射！ — 유리카는 존대'),
 (28413, '이런 얘긴 그만하죠,', '이런 얘긴 그만하자,', '#77', '토우야는 카티아 일행에게 반말'),
 (29586, '지랄맞게 바쁜', '더럽게 바쁜', '#78', '원문 くそ忙しい — 비속어 수위를 낮춘다'),
 (30033, '누나의 바론즈우가', '누나의 바론쥬가', '#79', '원문 バロンズゥ — 표기 통일'),
 (30328, '비 플레이트 대신에', 'B플레이트 대신에', '#79', '원문 ビー・プレート'),
 (28547, '이야기도 그럴까?', '이야기도 그럴까요?', '#80', '토우야는 연장자에게 존대'),
 (32211, '그 사람, 퓨리 일이라면', '그 애, 퓨리 일이라면', '#85', '마오가 토우야를 가리키는 말'),
 (29220, '목표, 놓쳤습니다...', '목표, 로스트...', '#81', '원문 目標、ロスト — 통신 용어'),
]
SC_SUB = [            # 전체 치환 (행 지정 없음)
 ('바론주', '바론쥬', '#75', '원문 バロンズゥ'),
 ('오리지날', '오리지널', '#70', '외래어 표기'),
]

# ══════════════════════════════════════════════════════════════════
#  D. 전투 대사 개별
# ══════════════════════════════════════════════════════════════════
BT_FIX = [
 (6917, '가만가만가만두지 않겠어!', '가만두지 않겠어!', '#75', '치환이 겹쳐 "가만"이 세 번 들어갔다'),
 # 한 칸이 모자라 줄이 넘치던 것 — 말줄임표를 덜어 맞춘다
 (10977, '[7e]로…', '[7e]로', '#83', '줄임표 3칸을 덜면 첫 줄이 한계 안에 들어간다'),
 (11326, '[7e]로…', '[7e]로', '#83', ''),
 (10926, '이걸로…', '이걸로', '#83', ''),
 (10941, '이걸로…', '이걸로', '#83', ''),
]
BT_SUB = [
 ('데드 론 푸운', '데드 론 푼', '#75', '원문 デッド・ロン・プーン'),
 ('끝장이야! 썬더', '끝이야! 썬더', '#75', '원문 終わりよ！'),
 ('내 바론주가', '내 바론쥬가', '#75', '원문 バロンズゥ'),
 ('바론주', '바론쥬', '#75', ''),
 ('손상경미,행동에 지장 없네!', '손상 경미, 행동에 지장 없어!', '#75', '카티아는 토우야에게 반말'),
 ('오리지날', '오리지널', '#70', ''),
]
# blk363/364 카티아 판본의 '알겠습니다' (원문 了解！) → 반말. 了解です！ 판본은 그대로.
BT_KATIA = [(11115, '알겠습니다!', '알았어!', '#75', '원문 了解！ — 了解です！ 판본(i11154)은 그대로 둔다')]

TR_SUB = [('오리지날', '오리지널', '#70', '편애작품 선택화면 — 외래어 표기')]


# ══════════════════════════════════════════════════════════════════
def patch_xlsx():
    from openpyxl import load_workbook
    wb = load_workbook(XLSX); ws = wb[wb.sheetnames[0]]; n = 0
    for row, old, new, iss, why in SC:
        c = ws.cell(row=row, column=10); v = str(c.value or '')
        if old in v:
            nv = v.replace(old, new); L(iss, 'R%d' % row, v, nv, why)
            if WRITE: c.value = nv
            n += 1
        else:
            L(iss, 'R%d' % row, '(못 찾음) ' + old, repr(v)[:80], why)
    k = 0
    for row in KATIA_ROWS:
        c = ws.cell(row=row, column=10); v = str(c.value or '')
        nv = to_banmal(v)
        if nv != v:
            if k < 40: L('#71·#74·#77·#79·#81·#82·#84·#85', 'R%d' % row, v, nv, '카티아 — 원문이 평어다')
            if WRITE: c.value = nv
            k += 1; n += 1
    L('카티아', '합계', '말투 정리', '%d개 턴' % k, '')
    for old, new, iss, why in SC_SUB:
        c2 = 0
        for r in range(2, ws.max_row + 1):
            cc = ws.cell(row=r, column=10); v = cc.value
            if not v or old not in str(v): continue
            nv = str(v).replace(old, new)
            if c2 < 2: L(iss, 'R%d' % r, str(v), nv, why)
            if WRITE: cc.value = nv
            c2 += 1; n += 1
        L(iss, '합계', '%s → %s' % (old, new), '%d건' % c2, '')
    if WRITE: wb.save(XLSX)
    return n


def patch_battle():
    d = json.load(open(BATTLE, encoding='utf-8')); ent = d['entries']; n = 0
    done = fail = 0
    for i, e in enumerate(ent):
        ko = e.get('ko') or ''
        if not needs_rewrap(ko): continue
        nv = rewrap(ko)
        if nv is None: fail += 1; continue
        if nv != ko:
            if done < 8: L('#83', 'i%d blk%s' % (i, e['blk']), ko, nv + '  %s' % [bw(x) for x in nv.split('\n')],
                           '인라인 코드가 들어가면 줄이 넘쳐 통째로 안 그려진다')
            if WRITE: e['ko'] = nv
            done += 1; n += 1
    # 2차: '(으)로' 는 기체명 세 가지 모두 '로' 가 맞다 — 칸을 3칸 아낀다
    for i, e in enumerate(ent):
        ko = e.get('ko') or ''
        if '[7e] (으)로' in ko or '[7e](으)로' in ko:
            nv = ko.replace('[7e] (으)로', '[7e]로').replace('[7e](으)로', '[7e]로')
            L('#83', 'i%d blk%s' % (i, e['blk']), ko, nv,
              '기체명 세 가지(벨제루트·그란티드·쿠스트웰) 모두 조사가 "로" 라 양쪽 표기가 필요 없다')
            if WRITE: e['ko'] = nv
            ko = nv; n += 1
    # 3차: 실제 한계(11/14)로 남은 것 다시 감기
    done2 = 0
    for i, e in enumerate(ent):
        ko = e.get('ko') or ''
        if not ko: continue
        if not any(bw(x) > (FIRST2 if k == 0 else REST) for k, x in enumerate(ko.split(chr(10)))): continue
        nv = rewrap(ko, FIRST2)
        if nv and nv != ko:
            if done2 < 8: L('#83', 'i%d blk%s' % (i, e['blk']), ko,
                            nv + '  %s' % [bw(x) for x in nv.split(chr(10))],
                            '실제 한계(첫 줄 11칸)로 다시 감음')
            if WRITE: e['ko'] = nv
            done2 += 1; n += 1
    L('#83', '합계', '폭 넘치는 줄 다시 감기', '1차 %d건 / 2차(실한계) %d건 / 못 감은 것 %d' % (done, done2, fail), '')
    for i, old, new, iss, why in BT_FIX + BT_KATIA:
        e = ent[i]; ko = e.get('ko') or ''
        if old in ko:
            nv = ko.replace(old, new); L(iss, 'i%d blk%s' % (i, e['blk']), ko, nv, why)
            if WRITE: e['ko'] = nv
            n += 1
        else:
            L(iss, 'i%d' % i, '(못 찾음) ' + old, repr(ko), why)
    for old, new, iss, why in BT_SUB:
        c = 0
        for i, e in enumerate(ent):
            ko = e.get('ko') or ''
            if old in ko:
                nv = ko.replace(old, new)
                if c < 2: L(iss, 'i%d blk%s' % (i, e['blk']), ko, nv, why)
                if WRITE: e['ko'] = nv
                c += 1; n += 1
        L(iss, '합계', '%s → %s' % (old, new), '%d건' % c, '')
    if WRITE:
        json.dump(d, open(BATTLE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return n


def patch_trans():
    d = json.load(open(TRANS, encoding='utf-8')); n = 0
    for old, new, iss, why in TR_SUB:
        for e in d['entries']:
            ko = e.get('ko') or ''
            if old in ko:
                nv = ko.replace(old, new); L(iss, e['off'], ko, nv, why)
                if WRITE: e['ko'] = nv
                n += 1
    if WRITE:
        json.dump(d, open(TRANS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return n


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print('모드:', '반영(--write)' if WRITE else '미리보기')
    a = patch_xlsx(); b = patch_battle(); c = patch_trans()
    for iss, w, bf, af, y in log:
        print('\n[%s] %s %s' % (iss, w, ('— ' + y) if y else ''))
        print('   - %s' % str(bf).replace('\n', ' ⏎ ')[:170])
        print('   + %s' % str(af).replace('\n', ' ⏎ ')[:170])
    print('\n합계: 시나리오 %d / 전투 %d / 시스템 %d' % (a, b, c))
