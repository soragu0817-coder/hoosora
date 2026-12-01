#!/usr/bin/env python3
"""구소라 한의사 사이트 빌더.

content/ 폴더의 각 .html 조각 맨 위에 JSON 머리말(<!--meta ... -->)을 두고,
이 스크립트가 공통 헤더·푸터·구조화 데이터를 붙여 docs/ 폴더에 완성본을 만듭니다.
GitHub Pages는 docs/ 폴더를 그대로 공개하면 됩니다.

사용:  python3 build.py
"""
import json, re, shutil, html
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "content"
OUT = ROOT / "docs"
ASSETS = ROOT / "assets"

# ── 사이트 공통 정보 (바뀌면 여기만 고치세요) ─────────────────────────
SITE = {
    # 도메인을 정하면 여기에 넣으세요. 예: "https://drsora.kr"
    # 비워 두면 canonical·sitemap 주소가 빠집니다.
    "base_url": "https://hoosora.kr",
    "site_name": "구소라 한의사의 피부·체형 이야기",
    "doctor": "구소라",
    "role": "후한의원 천안점 대표원장",
    "clinic": "후한의원 천안점",
    "address": "충남 천안시 동남구 만남로 52 문타워 3층",
    "address_short": "천안 동남구 신부동 · 천안터미널 도보 5~6분",
    "phone": "041-622-7073",
    "hours_weekday": "10:30 – 20:30",
    "hours_lunch": "13:30 – 14:30",
    "hours_weekend": "10:00 – 16:00",
    "reserve": "https://ca.hooclinic.co.kr/clinicPriceSide/reservation.php",
    # 네이버 예약 주소 (있으면 하단 네이버 버튼이 이 주소로 연결)
    "naver_booking": "https://m.place.naver.com/hospital/37803413/home",
    "consult": "https://ca.hooclinic.co.kr/contact/online.php",
    "kakao": "https://pf.kakao.com/_eNnPj",
    "homepage": "https://ca.hooclinic.co.kr/",
    "events": "https://ca.hooclinic.co.kr/clinicPrice/eventList.php",
    "cases": "https://ca.hooclinic.co.kr/board/bnfList3.php",
    # 검색엔진 소유확인 코드
    "naver_verify": "39f11d82fd0fb40640284da155b9c19200d7998a",
    "google_verify": "V4takhUUKI0iLC34rKnYgHMLg0czGFQ8cedgzhoE9HU",
    # 있으면 채우세요 (비우면 링크가 숨겨집니다)
    "naver_place": "https://m.place.naver.com/hospital/37803413/home",
    "blog": "",
    "instagram": "",
}

# 후한의원 천안점 홈페이지의 이벤트(시술 안내) 페이지. 주소가 바뀌면 여기 한 곳만 고치면 모든 칼럼에 반영됩니다.
# 개별 이벤트는 "이름 · 후한의원 천안점", 분야 전체 목록은 "천안 ○○ 이벤트 전체 보기"로 표시합니다. 가격은 적지 않습니다.
_V = "https://ca.hooclinic.co.kr/clinicPrice/clinicView.php?i="
_L = "https://ca.hooclinic.co.kr/clinicPrice/eventList.php?cate="
CLINIC_PAGES = {
    # 여드름
    "acne-all": ("천안 여드름 이벤트 전체 보기", _L + "2006"),
    "acne-package": ("4주·8주 맞춤 여드름 패키지", _V + "11028"),
    "agnes-fullface": ("아그네스 풀페이스", _V + "10805"),
    "acne-extraction-care": ("여드름 압출 케어", _V + "9507"),
    "acne-extraction-pdt": ("압출 + PDT 블루라이트", _V + "10458"),
    "acne-extraction-rosepeel": ("압출 + 로제필", _V + "10251"),
    # 등·가슴 여드름
    "back-acne-all": ("천안 등·가슴 여드름 이벤트 전체 보기", _L + "2003"),
    "back-acne-peel": ("등드름 후윤약초필링", _V + "9526"),
    # 여드름 흉터·자국
    "acne-mark-all": ("천안 여드름 흉터·자국 이벤트 전체 보기", _L + "1693"),
    "acne-mark-trans": ("파인 흉터 트랜스테라피", _V + "8558"),
    "acne-mark-dual": ("여드름 자국 듀얼테라피", _V + "9517"),
    "acne-mark-mt": ("깊은 흉터 엠티테라피", _V + "9516"),
    # 모공각화증
    "kp-all": ("천안 모공각화증 이벤트 전체 보기", _L + "2007"),
    "kp-peel": ("팔 모공각화증 후윤약초필링", _V + "9525"),
    # 편평사마귀·쥐젖·비립종
    "wart-all": ("천안 편평사마귀·쥐젖·비립종 이벤트 전체 보기", _L + "1744"),
    "flat-wart-removal": ("편평사마귀 개수별·부위별 제거", _V + "9522"),
    "skin-tag-removal": ("목 쥐젖 무제한 제거", _V + "10247"),
    "milia-removal": ("비립종 제거", _V + "10262"),
    # 점·한관종·피지샘증식증·잡티
    "blemish-all": ("천안 점·한관종·잡티 이벤트 전체 보기", _L + "2164"),
    "mole-removal": ("돌출점 제거", _V + "8622"),
    "syringoma-care": ("한관종 치료", _V + "9509"),
    "sebaceous-care": ("피지샘증식증 치료", _V + "9508"),
    "freckle-fullface": ("주근깨 풀페이스 제거", _V + "10932"),
    # 피부질환
    "skin-all": ("천안 피부질환 이벤트 전체 보기", _L + "2004"),
    "folliculitis-care": ("모낭염 치료", _V + "10484"),
    "seborrheic-care": ("지루성 피부염 치료", _V + "10518"),
    "atopic-care": ("아토피 피부염 치료", _V + "10517"),
    "psoriasis-care": ("건선 치료", _V + "10519"),
    # 리프팅 (지금은 연결된 칼럼 분야 없음)
    "lifting-all": ("천안 리프팅 이벤트 전체 보기", _L + "2127"),
    "inmode": ("인모드 FX·포마", _V + "10524"),
    "shrink": ("슈링크 유니버스 300샷", _V + "10246"),
    # 안면비대칭
    "fa-all": ("천안 안면비대칭 이벤트 전체 보기", _L + "2218"),
    "fa-trial": ("안면비대칭 교정 1회 체험", _V + "10806"),
    # 다이어트
    "diet-all": ("천안 다이어트 이벤트 전체 보기", _L + "1734"),
    "diet-dayo": ("다요정·다요스틱", _V + "8605"),
    "diet-migam": ("미감탕", _V + "9519"),
    "diet-migam-s": ("미감S시럽", _V + "9513"),
    "diet-bium": ("비움탕", _V + "9520"),
    "diet-pharmacopuncture": ("지방분해약침", _V + "9514"),
    "diet-rf": ("고주파 관리", _V + "9515"),
}

# 칼럼 머리말 "clinic": ["키"]와 topics가 쓰는 묶음. 개별 이벤트 먼저, 분야 전체 목록은 마지막.
CLINIC_GROUPS = {
    "acne": ["acne-package", "acne-extraction-care", "acne-extraction-pdt", "acne-extraction-rosepeel", "acne-all"],
    "agnes": ["agnes-fullface", "acne-package", "acne-all"],
    "back-acne": ["back-acne-peel", "back-acne-all"],
    "acne-mark": ["acne-mark-dual", "acne-mark-trans", "acne-mark-mt", "acne-mark-all"],
    "keratosis-pilaris": ["kp-peel", "kp-all"],
    "flat-wart": ["flat-wart-removal", "wart-all"],
    "skin-tag": ["skin-tag-removal", "wart-all"],
    "milia": ["milia-removal", "wart-all"],
    "mole": ["mole-removal", "blemish-all"],
    "syringoma": ["syringoma-care", "blemish-all"],
    "sebaceous": ["sebaceous-care", "blemish-all"],
    "freckle": ["freckle-fullface", "blemish-all"],
    "blemish-etc": ["blemish-all"],
    "skin": ["skin-all"],
    "folliculitis": ["folliculitis-care", "skin-all"],
    "seborrheic": ["seborrheic-care", "skin-all"],
    "atopic": ["atopic-care", "skin-all"],
    "psoriasis": ["psoriasis-care", "skin-all"],
    "lifting": ["inmode", "shrink", "lifting-all"],
    "facial-asymmetry": ["fa-trial", "fa-all"],
    "diet": ["diet-dayo", "diet-migam", "diet-migam-s", "diet-bium", "diet-all"],
    "diet-body": ["diet-pharmacopuncture", "diet-rf", "diet-all"],
}

# 칼럼 topics에 따라 자동으로 붙는 묶음
TOPIC_CLINIC = {
    "flat-wart/": ["flat-wart"],
    "acne/": ["acne"],
    "acne-mark/": ["acne-mark"],
    "acne/body/": ["back-acne"],
    "facial-asymmetry/": ["facial-asymmetry"],
    "diet/": ["diet"],
}

CLINIC_MAX_LINKS = 6


def clinic_box(meta):
    groups = list(meta.get("clinic", []))  # 직접 지정한 묶음이 먼저
    for t in meta.get("topics", []):
        groups += TOPIC_CLINIC.get(t, [])
    lists = [CLINIC_GROUPS.get(g, [g]) for g in dict.fromkeys(groups)]
    # 여러 묶음이 겹치면 개별 이벤트를 번갈아 먼저 넣고, 분야 전체 목록은 뒤로
    specific, overview = [], []
    for i in range(max((len(l) for l in lists), default=0)):
        for l in lists:
            if i < len(l):
                (overview if l[i].endswith("-all") else specific).append(l[i])
    keys = [k for k in dict.fromkeys(specific + overview) if k in CLINIC_PAGES][:CLINIC_MAX_LINKS]
    if not keys:
        return ""
    ps = "".join(
        f'<p><a href="{CLINIC_PAGES[k][1]}" target="_blank" rel="noopener">{CLINIC_PAGES[k][0]} · 후한의원 천안점 ›</a></p>'
        for k in keys)
    return f'\n<div class="article"><div class="links-box">{ps}</div></div>'


NAV = [
    ("질환 정보", "/#diseases"),
    ("칼럼", "/column/"),
    ("ABOUT US", "/doctor/"),
    ("오시는 길", "/clinic/"),
]


def rel(depth: int, href: str) -> str:
    """사이트 내부 절대경로(/x/)를 상대경로로 바꿔 어떤 호스팅에서도 동작하게."""
    if not href.startswith("/"):
        return href
    prefix = "../" * depth if depth else "./"
    target = href.lstrip("/")
    if target.startswith("#"):
        return prefix + "index.html" + target if depth else target
    if target == "":
        return prefix + "index.html"
    if target.endswith("/"):
        target += "index.html"
    elif "#" in target:
        p, h = target.split("#", 1)
        if p.endswith("/"):
            p += "index.html"
        target = p + "#" + h
    return prefix + target



ICON_NAVER = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5" fill="#03C75A"/><path d="M13.6 12.4 10.2 7.5H7.5v9h2.9v-4.9l3.4 4.9h2.7v-9h-2.9z" fill="#fff"/></svg>'
ICON_EVENT = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="9" width="17" height="11.5" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M2.8 9h18.4M12 9v11.5M12 9c-1.2-2.8-4.6-4.3-5.6-2.4C5.5 8.4 9 9 12 9zm0 0c1.2-2.8 4.6-4.3 5.6-2.4.9 1.8-2.6 2.4-5.6 2.4z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>'
ICON_PHONE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 3.5c.5-.5 1.3-.5 1.8 0l2.2 2.3c.5.5.5 1.2.1 1.7L9.4 9a12.3 12.3 0 0 0 5.6 5.6l1.5-1.3c.5-.4 1.2-.4 1.7.1l2.3 2.2c.5.5.5 1.3 0 1.8l-1.3 1.3c-1 1-2.6 1.3-3.9.7A18.6 18.6 0 0 1 4.6 8.7c-.6-1.3-.3-2.9.7-3.9z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>'
ICON_KAKAO = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5" fill="#FEE500"/><path d="M12 5.8c-3.9 0-7 2.4-7 5.4 0 1.9 1.3 3.6 3.3 4.6l-.7 2.6c-.1.3.2.5.4.3l3.1-2.1h.9c3.9 0 7-2.4 7-5.4s-3.1-5.4-7-5.4z" fill="#191919"/></svg>'

MENU = [
    ("후한의원 천안점", [
        ("ABOUT US", "/doctor/"),
        ("오시는 길", "/clinic/"),
        ("시술 후 주의사항", "/aftercare/"),
    ]),
    ("진료 분야", [
        ("여드름", "/acne/"),
        ("등드름·몸여드름", "/acne/body/"),
        ("여드름 자국·흉터", "/acne-mark/"),
        ("잡티", "/blemish/"),
        ("편평사마귀", "/flat-wart/"),
        ("피부질환", "/skin/"),
        ("다이어트 한약", "/diet/"),
        ("안면비대칭", "/facial-asymmetry/"),
        ("기타", "/etc/"),
    ]),
    ("칼럼", [
        ("전체 칼럼", "/column/"),
    ]),
]


def header(depth):
    links = "".join(f'<a href="{rel(depth, h)}"{' class="en"' if t.isascii() else ''}>{t}</a>' for t, h in NAV)
    groups = ""
    for title, items in MENU:
        lis = ""
        for t, h in items:
            ext = ' target="_blank" rel="noopener"' if h.startswith("http") else ""
            cls = ' class="en"' if t.isascii() else ""
            lis += f'<li><a href="{rel(depth, h)}"{ext}{cls}>{t}</a></li>'
        groups += f'<div class="menu-group"><p class="menu-h">{title}</p><ul>{lis}</ul></div>'
    S = SITE
    return f'''<header class="top">
  <div class="wrap top-in">
    <a class="brand brand-hoo" href="{rel(depth, '/')}" aria-label="후한의원 천안점 홈">
      <span class="brand-hoo-text">HOO CLINIC <span>CHEONAN</span></span>
    </a>
    <nav class="nav">{links}</nav>
    <a class="btn btn-sm top-reserve" href="{S["reserve"]}" target="_blank" rel="noopener">진료 예약</a>
    <button class="menu-btn" type="button" aria-label="전체 메뉴 열기" aria-expanded="false" aria-controls="site-menu"><span></span><span></span><span></span></button>
  </div>
</header>
<div class="menu-dim" hidden></div>
<nav class="menu-panel" id="site-menu" aria-label="전체 메뉴" hidden>
  <div class="menu-head">
    <span class="brand-hoo-text">HOO CLINIC <span>CHEONAN</span></span>
    <button class="menu-close" type="button" aria-label="메뉴 닫기">✕</button>
  </div>
  <a class="menu-home" href="{rel(depth, '/')}">홈</a>
  {groups}
  <div class="menu-cta">
    <a class="btn btn-ghost" href="{S["cases"]}" target="_blank" rel="noopener">치료 케이스</a>
    <a class="btn btn-ghost" href="{S["events"]}" target="_blank" rel="noopener">이벤트</a>
    <a class="btn" href="{S["consult"]}" target="_blank" rel="noopener">상담하기</a>
  </div>
</nav>'''


def contact_block():
    S = SITE
    return f'''<section class="contact" id="contact">
  <div class="wrap">
    <p class="eyebrow">CONTACT</p>
    <h2>진료 안내</h2>
    <div class="contact-grid">
      <div class="card"><span class="num">01</span><h3>주소</h3>
        <p>{S["address"]}</p><p class="muted">{S["address_short"]}</p></div>
      <div class="card"><span class="num">02</span><h3>진료시간</h3>
        <dl class="hours"><dt>평일</dt><dd>{S["hours_weekday"]}</dd>
        <dt>점심시간</dt><dd>{S["hours_lunch"]}</dd>
        <dt>주말</dt><dd>{S["hours_weekend"]} <span class="muted">(점심시간 없음)</span></dd></dl>
        <p class="muted small">휴진일은 예약 전 전화로 확인해 주세요.</p></div>
      <div class="card"><span class="num">03</span><h3>주차</h3>
        <p>건물 기계식 주차장 이용 가능</p>
        <p class="muted">RV·SUV는 들어가기 어려워요. 신부동 제5공영주차장 이용 시 주차권을 드립니다.</p></div>
    </div>
  </div>
</section>'''


def footer(depth):
    S = SITE
    extra = [("네이버 플레이스", S["naver_place"]), ("블로그", S["blog"]), ("인스타그램", S["instagram"])]
    extra_links = "".join(f'<a href="{u}" target="_blank" rel="noopener">{t}</a>' for t, u in extra if u)
    return f'''<footer class="foot">
  <div class="wrap foot-in">
    <div>
      <p class="foot-title">{S["site_name"]}</p>
      <p class="foot-tag">이름부터 정확히 구분하고, <strong>다시 생기는 이유까지 함께.</strong></p>
      <p class="muted">{S["role"]} {S["doctor"]}</p>
    </div>
    <div>
      <p class="foot-h">병원 정보</p>
      <p>{S["address"]}<br>평일 {S["hours_weekday"]} (점심 {S["hours_lunch"]}) · 주말 {S["hours_weekend"]}<br>
      <a href="tel:{S["phone"]}">{S["phone"]}</a> · <a href="{S["homepage"]}" target="_blank" rel="noopener">후한의원 천안점 홈페이지</a></p>
    </div>
    <div class="foot-links">
      <p class="foot-h">바로가기</p>
      <a href="{S["reserve"]}" target="_blank" rel="noopener">온라인 예약</a>
      <a href="{S["kakao"]}" target="_blank" rel="noopener">카카오톡 상담</a>
      <a href="{S["events"]}" target="_blank" rel="noopener">시술 안내·이벤트</a>
      {extra_links}
    </div>
  </div>
  <div class="wrap foot-note">
    <a href="{rel(depth, '/policy/')}">콘텐츠 작성 원칙</a> · 이 사이트의 글은 일반적인 건강 정보이며 진료를 대신하지 않습니다. 효과와 경과는 개인의 상태에 따라 다를 수 있습니다.
  </div>
</footer>
<div class="bottom-bar" role="navigation" aria-label="예약·문의">
  <a href="{S["naver_booking"] or S["reserve"]}" target="_blank" rel="noopener" aria-label="네이버 예약">{ICON_NAVER}<span>네이버 예약</span></a>
  <a href="tel:{S["phone"]}" aria-label="전화하기 {S["phone"]}">{ICON_PHONE}<span>전화하기</span></a>
  <a href="{S["kakao"]}" target="_blank" rel="noopener" aria-label="카카오톡 상담">{ICON_KAKAO}<span>카카오톡</span></a>
</div>'''


def clinic_ld():
    S = SITE
    d = {
        "@context": "https://schema.org",
        "@type": "MedicalClinic",
        "name": S["clinic"],
        "telephone": S["phone"],
        "url": S["homepage"],
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "동남구 만남로 52 문타워 3층",
            "addressLocality": "천안시",
            "addressRegion": "충청남도",
            "addressCountry": "KR",
        },
        "openingHoursSpecification": [
            {"@type": "OpeningHoursSpecification",
             "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
             "opens": "10:30", "closes": "20:30"},
            {"@type": "OpeningHoursSpecification",
             "dayOfWeek": ["Saturday", "Sunday"], "opens": "10:00", "closes": "16:00"},
        ],
        "medicalSpecialty": "Dermatology",
        "employee": {"@type": "Physician", "name": S["doctor"], "jobTitle": S["role"]},
    }
    return d


def faq_ld(body):
    """본문의 <details class="faq"><summary>Q</summary><div>A</div></details> 를 FAQPage로."""
    items = re.findall(r'<details class="faq">\s*<summary>(.*?)</summary>\s*<div>(.*?)</div>\s*</details>', body, re.S)
    if not items:
        return None
    strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": strip(q),
             "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in items
        ],
    }


def page_ld(meta, url):
    if meta.get("type") != "article":
        return None
    d = {
        "@context": "https://schema.org",
        "@type": "MedicalWebPage",
        "headline": meta["h1"],
        "description": meta["description"],
        "inLanguage": "ko-KR",
        "dateModified": meta.get("updated") or meta.get("date", ""),
        "datePublished": meta.get("date") or meta.get("updated", ""),
        "author": {"@type": "Physician", "name": SITE["doctor"], "jobTitle": SITE["role"]},
        "reviewedBy": {"@type": "Physician", "name": SITE["doctor"]},
        "about": {"@type": "MedicalCondition", "name": meta.get("condition", meta["h1"])},
    }
    if url:
        d["url"] = url
    return d


def reviewer_box(meta, depth):
    if meta.get("type") != "article":
        return ""
    return f'''<aside class="reviewer">
  <img class="reviewer-photo" src="{rel(depth, '/assets/doctor-face.webp')}" width="200" height="200" alt="구소라 한의사">
  <div>
    <p class="muted small">감수 한의사</p>
    <p><a href="{rel(depth, '/doctor/')}"><strong>{SITE["doctor"]}</strong></a> · {SITE["role"]}</p>
    <p class="reviewer-note">{meta.get("note", "")}</p>
    <p class="muted small">{"작성" if meta.get("kind") == "column" else "최종 수정"} {meta.get("updated") or meta.get("date", "")}</p>
  </div>
</aside>'''


def breadcrumb(meta, depth):
    if meta["path"] == "":
        return ""
    parent = ""
    if meta.get("parent"):
        name, href = meta["parent"]
        parent = f'<a href="{rel(depth, href)}">{name}</a> › '
    return f'<nav class="crumb wrap"><a href="{rel(depth, "/")}">홈</a> › {parent}<span{' class="en"' if meta.get("crumb", "").isascii() else ''}>{meta.get("crumb", meta["h1"])}</span></nav>'


def cover_hero(meta, body):
    """meta에 cover가 있으면 본문 첫 제목·결론 문단을 꺼내 사진과 나란히 놓는다."""
    if not meta.get("cover"):
        return "", body
    m = re.search(r'(<p class="eyebrow">.*?</p>\s*)?<h1>.*?</h1>\s*(<p class="answer">.*?</p>)?', body, re.S)
    if not m:
        return "", body
    head = m.group(0)
    body = body[:m.start()] + body[m.end():]
    alt = meta.get("cover_alt", meta["h1"])
    hero = f'''<section class="page-hero"><div class="wrap page-hero-in">
  <div class="page-hero-text">{head}</div>
  <figure class="page-hero-img" style="--pos:{meta.get('cover_pos', '50% 50%')}"><img src="/{meta["cover"]}" width="880" height="1100" alt="{alt}"></figure>
</div></section>'''
    return hero, body


import hashlib
CSS_VER = hashlib.md5((ASSETS / "style.css").read_bytes()).hexdigest()[:8]
JS_VER = hashlib.md5((ASSETS / "check.js").read_bytes() + (ASSETS / "slider.js").read_bytes() + (ASSETS / "menu.js").read_bytes()).hexdigest()[:8]


def render(meta, body):
    hero, body = cover_hero(meta, body)
    body = hero + body
    depth = meta["path"].count("/")
    url = (SITE["base_url"].rstrip("/") + "/" + meta["path"]) if SITE["base_url"] else ""
    lds = [x for x in (clinic_ld() if meta["path"] == "" else None, page_ld(meta, url), faq_ld(body)) if x]
    ld_html = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    canonical = f'<link rel="canonical" href="{url}">' if url else ""
    og_url = f'<meta property="og:url" content="{url}">' if url else ""
    # 본문 안의 /경로 링크를 상대경로로
    body = re.sub(r'(href|src)="(/[^"]*)"', lambda m: f'{m.group(1)}="{rel(depth, m.group(2))}"', body)
    css = rel(depth, "/assets/style.css")
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{meta["title"]}</title>
<meta name="description" content="{meta["description"]}">
<meta name="author" content="{SITE["doctor"]}">
<meta name="robots" content="index, follow, max-image-preview:large">
{f'<meta name="naver-site-verification" content="{SITE["naver_verify"]}">' if SITE["naver_verify"] else ""}
{f'<meta name="google-site-verification" content="{SITE["google_verify"]}">' if SITE["google_verify"] else ""}
{canonical}
<meta property="og:type" content="{'article' if meta.get('type') == 'article' else 'website'}">
<meta property="og:title" content="{meta["title"]}">
<meta property="og:description" content="{meta["description"]}">
<meta property="og:site_name" content="{SITE["site_name"]}">
<meta property="og:locale" content="ko_KR">
{og_url}
{f'<meta property="og:image" content="{SITE["base_url"].rstrip("/")}/assets/doctor.webp">' if SITE["base_url"] else ""}
<meta name="theme-color" content="#ffffff">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Noto+Serif+KR:wght@400;500;600&family=Noto+Sans+KR:wght@300;400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{css}?v={CSS_VER}">
{ld_html}
</head>
<body>
{header(depth)}
{breadcrumb(meta, depth)}
<main>
{body}
{reviewer_box(meta, depth) if meta.get("type") == "article" else ""}
</main>
{contact_block() if meta.get("contact", True) else ""}
{footer(depth)}
<script src="{rel(depth, '/assets/menu.js')}?v={JS_VER}" defer></script>
<script src="{rel(depth, '/assets/check.js')}?v={JS_VER}" defer></script>
{f'<script src="{rel(depth, "/assets/slider.js")}?v={JS_VER}" defer></script>' if 'class="slider"' in body else ""}
</body>
</html>
'''


def load(f):
    text = f.read_text(encoding="utf-8")
    m = re.match(r"<!--meta\s*(\{.*?\})\s*-->\s*", text, re.S)
    return json.loads(m.group(1)), text[m.end():]


def column_card(c):
    return (f'<a class="col-card" href="/{c["path"]}"><span class="col-date">{c["date"]}</span>'
            f'<strong>{c["h1"]}</strong><span class="col-sum">{c["description"]}</span></a>')


def column_list_page(cols):
    cards = "".join(column_card(c) for c in cols) or '<p class="muted">곧 첫 칼럼이 올라옵니다.</p>'
    meta = {
        "path": "column/", "crumb": "칼럼",
        "title": "칼럼 | 구소라 한의사의 피부·체형 이야기",
        "h1": "진료실에서 자주 받는 질문, 칼럼",
        "description": "천안 후한의원 구소라 한의사가 진료실에서 자주 받는 여드름, 여드름 자국, 편평사마귀, 다이어트 한약, 안면비대칭 질문을 칼럼으로 정리합니다.",
    }
    body = f'''<article class="article">
  <p class="eyebrow">COLUMN</p>
  <h1>{meta["h1"]}</h1>
  <p class="lead">진료실에서 실제로 자주 받는 질문 하나를 골라, 짧고 정확하게 답합니다.</p>
  <div class="col-list">{cards}</div>
</article>'''
    return meta, body


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ASSETS, OUT / "assets")
    items = [load(f) for f in sorted(SRC.glob("*.html"))]
    cols = [load(f) for f in sorted((SRC / "column").glob("*.html"))] if (SRC / "column").exists() else []
    cols.sort(key=lambda x: x[0]["date"], reverse=True)
    col_metas = [c[0] for c in cols]
    items += cols
    items.append(column_list_page(col_metas))
    pages = []
    for meta, body in items:
        if "<!--LATEST_COLUMNS-->" in body:
            latest = "".join(column_card(c) for c in col_metas[:3])
            body = body.replace("<!--LATEST_COLUMNS-->", f'<div class="col-list">{latest}</div>' if latest else "")
        if "<!--HUB_COLUMNS-->" in body:
            hub_cols = [c for c in col_metas if meta["path"] in c.get("topics", [])]
            cards = "".join(column_card(c) for c in hub_cols) or '<p class="muted">이 분야의 칼럼이 곧 올라옵니다.</p>'
            body = body.replace("<!--HUB_COLUMNS-->", f'<div class="col-list">{cards}</div>')
        if meta.get("type") == "article" and meta.get("kind") != "column":
            rel_cols = [c for c in col_metas if meta["path"] in c.get("topics", [])][:5]
            if rel_cols:
                lis = "".join(f'<li><a href="/{c["path"]}">{c["h1"]}</a></li>' for c in rel_cols)
                body += f'\n<div class="article"><h2>관련 칼럼</h2><ul>{lis}</ul></div>'
        if meta.get("kind") == "column":
            rel_dis = [m for m, _ in items if m.get("type") in ("article", "hub") and m.get("kind") != "column" and m["path"] in meta.get("topics", [])]
            if rel_dis:
                lis = "".join(f'<li><a href="/{m["path"]}">{m["h1"]}</a></li>' for m, _ in [(x, None) for x in rel_dis])
                body += f'\n<div class="article"><h2>더 자세한 질환 정보</h2><ul>{lis}</ul></div>'
            body += clinic_box(meta)
        dest = OUT / meta["path"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(meta, body), encoding="utf-8")
        pages.append(meta)
        print("built", dest.relative_to(ROOT))
    (OUT / ".nojekyll").write_text("")
    # GitHub Pages 맞춤 도메인
    if SITE["base_url"]:
        (OUT / "CNAME").write_text(SITE["base_url"].split("//", 1)[1].rstrip("/") + "\n")
    base = SITE["base_url"].rstrip("/")
    robots = "User-agent: *\nAllow: /\n"
    if base:
        urls = "".join(
            f"<url><loc>{base}/{p['path']}</loc>{'<lastmod>'+(p.get('updated') or p.get('date'))+'</lastmod>' if (p.get('updated') or p.get('date')) else ''}</url>"
            for p in pages)
        (OUT / "sitemap.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
            encoding="utf-8")
        robots += f"Sitemap: {base}/sitemap.xml\n"
    (OUT / "robots.txt").write_text(robots)


if __name__ == "__main__":
    main()
