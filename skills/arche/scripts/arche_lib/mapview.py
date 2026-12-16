"""Render map.html from an atlas. The viewer reads one JSON block; no source text is embedded."""
import json
from html import escape
from string import Template

from .columnmap import column_block
from . import __version__
from .report import _csp

_TEXT = {
    "map": ("Map", "지도"), "flows": ("Flows", "흐름"), "list": ("List", "목록"),
    "search": ("Search parts, files, routes  /", "부품·파일·라우트 검색  /"), "theme": ("Toggle dark mode", "다크 모드 전환"),
    "files": ("files", "개 파일"), "lines": ("lines", "줄"), "symbols": ("symbols", "심볼"), "parts": ("parts", "개 부품"),
    "files_title": ("Files", "파일"), "part": ("Part", "부품"), "file": ("File", "파일"), "routes": ("Endpoints", "엔드포인트"),
    "uses": ("Uses", "여기가 쓰는 곳"), "usedby": ("Used by", "여기를 쓰는 곳"),
    "evidence": ("Evidence", "근거"), "open": ("Open in the report", "리포트에서 열기"), "enter": ("Open this part", "이 부품 열기"),
    "report": ("Open the full report", "전체 리포트 열기"), "onmap": ("Show on the map", "지도에서 보기"),
    "prev": ("Previous", "이전"), "next": ("Next", "다음"),
    "verified": ("Static import the scan resolved", "스캔이 해석한 정적 import"),
    "inferred": ("Inferred: HTTP method and path match, or an inferred import", "추론: HTTP 메서드·경로 일치 또는 추론된 import"),
    "cited": ("Cited by the map author; the line exists, open it to judge the claim", "지도 작성자가 인용함. 줄의 존재만 확인했으니 열어서 판단하세요"),
    "hint": ("Select a card for details. Select it again to open it.", "카드를 선택하면 상세가 보이고, 다시 선택하면 안으로 들어갑니다."),
    "densehint": ("Many links here are drawn faint. Point at or select a card to see its own.",
                  "연결이 많아 흐리게 그렸습니다. 카드에 마우스를 올리거나 선택하면 그 카드의 연결만 보입니다."),
    "unnamed": ("Not named yet", "이름 미확정"), "undescribed": ("No description", "설명 없음"), "nosummary": ("No summary", "요약 없음"),
    "unassigned": ("Files in no part", "부품에 속하지 않은 파일"), "described": ("described", "설명됨"),
    "changed": ("changed", "변경됨"), "audit": ("audit", "감사 후보"),
    "auto": ("This map was drawn from folders. Write map.json to name the parts.", "폴더를 기준으로 자동으로 그린 지도입니다. map.json을 쓰면 부품에 이름이 붙습니다."),
    "empty": ("Nothing to show at this level.", "이 단계에 표시할 것이 없습니다."), "noflows": ("No flows in this map.", "이 지도에는 흐름이 없습니다."),
    "nohits": ("No matches.", "일치하는 항목이 없습니다."), "listhint": ("Every part and file as plain text.", "모든 부품과 파일을 글로 나열합니다."),
    "screens": ("Screens", "화면"), "changes": ("Changes", "변경"), "findings": ("Audit", "감사"),
    "edit": ("Open in editor", "편집기에서 열기"), "zoomin": ("Zoom in", "확대"), "zoomout": ("Zoom out", "축소"), "fit": ("Fit", "맞춤"),
    "x_button": ("Export", "내보내기"), "x_title": ("Save this view as an image", "지금 화면을 이미지로 저장"),
    "x_svg": ("Save as SVG", "SVG로 저장"), "x_png": ("Save as PNG", "PNG로 저장"), "x_copy": ("Copy as PNG", "PNG로 복사"),
    "x_card": ("Share card (1200×630)", "공유 카드 (1200×630)"),
    "x_cardhint": ("This view with the project's name and counts, sized for link previews and posts",
                   "지금 화면에 프로젝트 이름과 숫자를 더한 이미지. 링크 미리보기·게시물 크기"),
    "c_parts": ("parts", "부품"), "c_files": ("files read", "읽은 파일"), "c_columns": ("columns traced", "추적한 컬럼"),
    "c_routes": ("endpoints", "엔드포인트"), "c_links": ("links the scan resolved", "스캔이 확인한 연결"), "c_top": ("Top level", "전체 지도"),
    "x_saved": ("Saved {f}", "{f} 저장함"), "x_copied": ("Copied the image", "이미지를 복사했습니다"),
    "x_nocopy": ("This browser can't copy images here. Save as PNG instead.", "이 브라우저에서는 이미지 복사가 안 됩니다. PNG로 저장해 주세요."),
    "x_failed": ("This browser couldn't make the PNG. Save as SVG instead.", "이 브라우저에서 PNG를 만들지 못했습니다. SVG로 저장해 주세요."),
    "findingshint": ("Review candidates, not confirmed defects. Open the cited line before changing anything.",
                     "확정된 결함이 아니라 검토 후보입니다. 수정 전에 인용된 줄을 열어 확인하세요."),
    "changeshint": ("Files changed in the compared Git range, grouped by part.", "비교한 Git 범위에서 바뀐 파일을 부품별로 묶었습니다."),
    "nopart": ("No part", "부품 없음"),
    "st_added": ("added", "추가"), "st_modified": ("modified", "수정"), "st_deleted": ("deleted", "삭제"), "st_renamed": ("renamed", "이름 변경"),
    "facts": ("Scan summary", "스캔 요약"),
    "factsnote": ("Counted by the scan, not written by anyone. A summary in map.json takes its place.",
                  "스캔이 센 숫자이고 누가 쓴 설명이 아닙니다. map.json에 요약을 쓰면 그것이 대신 보입니다."),
    "f_routes": ("endpoints {n}", "엔드포인트 {n}"), "f_writes": ("tables written {n}", "만드는 테이블 {n}"),
    "f_reads": ("outside tables read {n}", "읽는 바깥 테이블 {n}"), "f_tests": ("test files {n}", "테스트 파일 {n}"),
    "usedby_n": ("used by {n}", "쓰이는 곳 {n}"), "tables_n": ("{n} tables", "테이블 {n}개"), "table_1": ("1 table", "테이블 1개"),
    "k_import": ("imports {x}", "import {x}"), "k_read": ("reads {x}", "{x} 읽음"), "k_reference": ("refs {x}", "참조 {x}"),
    "k_http": ("HTTP {x}", "HTTP {x}"), "k_package": ("package", "패키지"), "k_cited": ("cited", "인용"),
    "p_cols": ("{n} columns", "컬럼 {n}"), "p_col1": ("1 column", "컬럼 1"), "p_verified": ("verified", "확인됨"), "p_inferred": ("inferred", "추론"),
    "p_cut": ("stopped at the walk limit", "걸음 한도에서 멈춤"),
    "p_down": ("Where it goes", "하류"), "p_up": ("Where it comes from", "상류"),
    "p_reach": ("Columns it reaches", "닿는 컬럼"), "p_from": ("Columns it comes from", "오는 컬럼"),
    "p_used": ("Tables that filter, join or group on it", "조건·조인·묶음으로 쓰는 테이블"),
    "p_outside": ("Tables outside the scan", "스캔 밖 테이블"),
    "p_none": ("No other column is computed from this one.", "이 컬럼으로 계산되는 다른 컬럼이 없습니다."),
    "p_noneup": ("The scan found no column this one is computed from.", "이 컬럼을 계산하는 원천 컬럼을 찾지 못했습니다."),
    "p_note": ("Read from the SQL without running it. Open inferred steps before relying on them.",
               "SQL을 실행하지 않고 읽은 결과입니다. 추론 단계는 열어서 확인하세요."),
    "p_off": ("Leave the column path", "경로 끄기"), "p_column": ("Column", "컬럼"),
    "p_pr": ("Columns this change touches ({n})", "이 변경이 바꾼 컬럼 {n}개"),
    "p_hint": ("Search a column to light its path on the map.", "컬럼을 검색하면 지도 위에 그 컬럼의 경로가 켜집니다."),
    "p_toolarge": ("The column graph has {n} edges, too many to embed; the report lists the columns.",
                   "컬럼 간선이 {n}개라 지도에 넣지 않았습니다. 컬럼은 리포트에 있습니다."),
    "p_direction": ("Arrows run the way the value flows.", "화살표는 값이 흐르는 방향입니다."),
    "direction": ("Arrows run from the file that uses to the file it uses.", "화살표는 쓰는 쪽에서 쓰이는 쪽으로 향합니다."),
    "rule_unused-private-symbol": ("Unused private symbol", "쓰이지 않는 비공개 심볼"),
    "rule_unused-internal-export": ("Unused internal export", "쓰이지 않는 내부 export"),
    "rule_duplicate-block": ("Identical function bodies", "본문이 같은 함수"),
    "rule_isolated-module": ("Isolated module", "고립된 모듈"),
    "rule_unused-private-member": ("Unused private member", "쓰이지 않는 private 멤버"),
    "rule_unused-nonpublic-type": ("Unused non-public type", "쓰이지 않는 비공개 타입"),
    "kind_ui": ("screen", "화면"), "kind_service": ("service", "서비스"), "kind_worker": ("worker", "워커"), "kind_library": ("library", "라이브러리"),
    "kind_data": ("data", "데이터"), "kind_test": ("test", "테스트"), "kind_script": ("script", "스크립트"), "kind_config": ("config", "설정"),
    "kind_external": ("external", "외부"), "kind_loose": ("in no part", "부품 밖"),
    "rootfiles": ("Root files", "루트 파일"), "otherfolders": ("Other folders", "기타 폴더"),
    "scanned": ("Read {n} files", "파일 {n}개를 읽었습니다"),
    "r_impact": ("What it affects", "영향 받는 곳"), "r_deps": ("What it relies on", "기대는 곳"),
    "r_impacthint": ("Files that use this, directly or through other files: what to check when it changes.",
                     "이걸 직접 또는 다른 파일을 거쳐 쓰는 파일입니다. 바꿀 때 확인할 곳입니다."),
    "r_depshint": ("Files this uses, directly or through other files: what it needs to work.",
                   "이게 직접 또는 다른 파일을 거쳐 쓰는 파일입니다. 이게 돌아가려면 필요한 곳입니다."),
    "r_noimpact": ("No other file uses this one.", "이걸 쓰는 다른 파일이 없습니다."),
    "r_nodeps": ("This uses no other scanned file.", "이게 쓰는 다른 파일이 스캔에 없습니다."),
    "r_files": ("{n} files", "파일 {n}"), "r_seeds": ("{n} files in this part", "이 부품의 파일 {n}개"),
    "r_parts": ("By part", "부품별"), "r_list": ("Files, nearest first", "가까운 순서의 파일"), "r_hop": ("{n} steps", "{n}단계"),
    "r_note": ("Found from static imports, file references and table reads, not from running the code. Inferred steps are listed but not followed further; the PR comment counts the same way.",
               "코드를 실행하지 않고 정적 import, 파일 참조, 테이블 읽기로 찾은 후보입니다. 추론으로 닿은 파일은 목록에만 넣고 그 너머로는 따라가지 않으며, PR 코멘트도 같은 방식으로 셉니다."),
    "r_off": ("Leave this path", "경로 끄기"),
    "r_pr": ("This change", "이 변경"), "r_prseeds": ("{n} changed files", "바뀐 파일 {n}개"),
    "hotspots": ("Hotspots", "핫스팟"),
    "hotspotshint": ("Code files where complexity meets coupling or frequent change. Places to look first, not defects. Copy a fix task into an agent.",
                     "복잡도와 결합도, 또는 잦은 변경이 겹치는 코드 파일입니다. 결함이 아니라 먼저 볼 곳이며, 수정 작업을 복사해 에이전트에 붙여 넣을 수 있습니다."),
    "h_rank": ("Hotspot #{n}", "핫스팟 #{n}"), "h_count": ("{n} hotspots", "핫스팟 {n}"),
    "h_branches": ("{n} branch points", "분기 {n}개"), "h_coupling": ("{n} importers · {m} imports", "import 받음 {n} · import 함 {m}"),
    "h_churn": ("changed in {n} of the last {m} commits", "최근 커밋 {m}개 중 {n}개에서 바뀜"), "h_cycle": ("in an import cycle", "import 순환 안"),
    "h_funcs": ("Most complex functions", "가장 복잡한 함수"), "h_fn": ("line {l}, {n}", "{l}줄, 분기 {n}"), "h_copies": ("Same content", "내용이 같은 파일"),
    "h_task": ("Fix task", "수정 작업"), "h_copy": ("Copy fix task", "수정 작업 복사"), "h_copied": ("Copied", "복사됨"),
    "h_button": ("{n} hotspots to look at first", "먼저 볼 핫스팟 {n}곳"),
    "h_count_1": ("1 hotspot", "핫스팟 1"), "h_button_1": ("1 hotspot to look at first", "먼저 볼 핫스팟 1곳"),
    "r_files_1": ("1 file", "파일 1"), "r_seeds_1": ("1 file in this part", "이 부품의 파일 1개"), "r_hop_1": ("1 step", "1단계"),
    "r_prseeds_1": ("1 changed file", "바뀐 파일 1개"), "r_prbutton_1": ("What this change affects (1 file)", "이 변경이 영향 주는 곳 (바뀐 파일 1)"),
    "r_prbutton": ("What this change affects ({n} files)", "이 변경이 영향 주는 곳 (바뀐 파일 {n})"),
    "loosenote": ("Files no part in map.json claims. Add their folders to a part's paths to place them.",
                  "map.json의 어느 부품에도 들지 않은 파일입니다. 그 폴더를 부품의 paths에 넣으면 자리를 찾습니다."),
}


# {path} is the absolute file path and {line} the first cited line.
EDITORS = {
    "vscode": "vscode://file/{path}:{line}",
    "cursor": "cursor://file/{path}:{line}",
    "zed": "zed://file/{path}:{line}",
    "idea": "idea://open?file={path}&line={line}",
}


def render_map(template, atlas, lang="en", report="report.html", editor=None, columns=None, seeds=()):
    """map.html for an atlas; `columns` is this snapshot's columns.json, when the scan read SQL, and
    `seeds` the columns a compared change touches, which the map opens on."""
    pick = 1 if lang == "ko" else 0
    data = {**atlas, "report": report, "arche_version": __version__, "t": {key: pair[pick] for key, pair in _TEXT.items()}}
    block = column_block(columns, [item["path"] for item in atlas["files"]])
    if block is not None:
        data["columns"] = block
        if seeds:
            data["column_seeds"] = sorted(seeds)
    if editor:
        data["editor"] = {"url": EDITORS[editor["name"]], "root": editor["root"].rstrip("/")}
    data["stats"] = {key: value for key, value in atlas["stats"].items() if key != "unassigned"}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return Template(template).substitute(
        csp=_csp(template) + "; img-src blob:", lang=escape(lang, quote=True), title=escape(atlas["project"]["name"]), data=payload,
        noscript=escape(("지도를 보려면 JavaScript가 필요합니다. 리포트는 " if pick else "The map needs JavaScript. The report is ") + report))
