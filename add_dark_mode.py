#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 QA 工具 HTML 加深色模式"""

HTML_PATH = r'e:\AI\项目\TextGrid标注质检工具\TextGrid标注质检工具-1120修改版.html'

with open(HTML_PATH, 'r', encoding='utf-8') as f:
    html = f.read()

# -------- 1. 在 </style> 前插入深色覆盖 CSS --------
DARK_CSS = r'''
/* ========== 深色模式覆盖 ========== */
body[data-theme="dark"]{
  background:#0f172a!important;color:#e2e8f0!important;
}
body[data-theme="dark"] button,body[data-theme="dark"] input,body[data-theme="dark"] select,body[data-theme="dark"] textarea{color:#e2e8f0!important}
body[data-theme="dark"] #toolbar{background:linear-gradient(#1e293b,#151e2e)!important;border-color:#334155!important}
body[data-theme="dark"] #toolbar .title{color:#cbd5e1!important}
body[data-theme="dark"] .tb-btn{background:#1e293b!important;border-color:#475569!important;color:#e2e8f0!important}
body[data-theme="dark"] .tb-btn:hover{background:#2a3a52!important;border-color:#6366f1!important}
body[data-theme="dark"] select.tb-sel,body[data-theme="dark"] .tb-num{background:#1e293b!important;border-color:#475569!important;color:#e2e8f0!important}
body[data-theme="dark"] .tb-sep{background:#334155!important}
body[data-theme="dark"] .tb-label,body[data-theme="dark"] #fileInfo{color:#94a3b8!important}
body[data-theme="dark"] #batchBar{background:#2d2a1e!important;border-color:#6b5b1f!important;color:#fbbf24!important}
body[data-theme="dark"] #emptyState{color:#94a3b8!important}
body[data-theme="dark"] #dropZone{background:#1e293b!important;border-color:#475569!important;color:#e2e8f0!important}
body[data-theme="dark"] #dropZone:hover,body[data-theme="dark"] #dropZone.over{background:#2a3a52!important;border-color:#6366f1!important}
body[data-theme="dark"] #dropZone .big,body[data-theme="dark"] .guide,body[data-theme="dark"] .vl-card{color:#e2e8f0!important}
body[data-theme="dark"] .guide,body[data-theme="dark"] .vl-card{background:#1e293b!important;border-color:#475569!important}
body[data-theme="dark"] .guide .safe{color:#34d399!important}
body[data-theme="dark"] #guideBar{background:linear-gradient(90deg,#1e293b,#1a2e2e)!important;border-color:#334155!important}
body[data-theme="dark"] #guideBar .gb-title{color:#38bdf8!important}
body[data-theme="dark"] #guideBar .step{background:#1e293b!important;border-color:#475569!important;color:#cbd5e1!important}
body[data-theme="dark"] #guideBar .keys,body[data-theme="dark"] .lg{color:#94a3b8!important}
body[data-theme="dark"] #scrollArea{background:#0f172a!important}
body[data-theme="dark"] #gutter{background:#1e293b!important;border-color:#334155!important}
body[data-theme="dark"] #gutter .g-row{border-color:#334155!important;color:#94a3b8!important}
body[data-theme="dark"] #gutter .g-ruler{background:#1e293b!important}
body[data-theme="dark"] #ruler{background:#1e293b!important;border-color:#334155!important}
body[data-theme="dark"] #ruler .tick{border-color:#334155!important}
body[data-theme="dark"] #ruler .tick span{color:#94a3b8!important}
body[data-theme="dark"] .row,body[data-theme="dark"] .tier-row{border-color:#334155!important}
body[data-theme="dark"] .fb-row{background:#1a1e2e!important;border-color:#334155!important}
body[data-theme="dark"] .spec-row{background:#0a0e17!important;border-color:#334155!important}
body[data-theme="dark"] .cell{border-color:#475569!important;background:#1e293b!important;color:#e2e8f0!important}
body[data-theme="dark"] .cell:hover{background:#2a3a52!important}
body[data-theme="dark"] .cell.sel{outline-color:#818cf8!important}
body[data-theme="dark"] .cell-sil{color:#64748b!important}
body[data-theme="dark"] .cell-sp{background:#334155!important;color:#fbbf24!important}
body[data-theme="dark"] .tag-chip{background:#312e81!important;color:#a5b4fc!important;border-color:#4338ca!important}
body[data-theme="dark"] .overlap-tag{background:#78350f!important;color:#fbbf24!important;border-color:#b45309!important}
body[data-theme="dark"] .delete-tag{background:#7f1d1d!important;color:#fca5a5!important;border-color:#b91c1c!important}
body[data-theme="dark"] #playhead{background:#f43f5e!important}
body[data-theme="dark"] #detailBar{background:#1e293b!important;border-color:#334155!important}
body[data-theme="dark"] #selTitle{color:#e2e8f0!important}
body[data-theme="dark"] #selTitle.muted,body[data-theme="dark"] #selIssue{color:#94a3b8!important}
body[data-theme="dark"] .iss-msg{color:#94a3b8!important}
body[data-theme="dark"] .det-col{background:#1a2332!important;border-color:#475569!important;color:#e2e8f0!important}
body[data-theme="dark"] .det-text{color:#e2e8f0!important}
body[data-theme="dark"] .tchk{background:#1e293b!important;border-color:#475569!important;color:#cbd5e1!important}
body[data-theme="dark"] .tchk.checked{background:#3b1e1e!important;border-color:#ef4444!important;color:#fca5a5!important}
body[data-theme="dark"] .ann-form .af-l{color:#94a3b8!important}
body[data-theme="dark"] .af-wrap .af-in{background:#1e293b!important;border-color:#475569!important;color:#e2e8f0!important}
body[data-theme="dark"] .modal-box{background:#1e293b!important;color:#e2e8f0!important;border:1px solid #334155!important}
body[data-theme="dark"] .modal-box h3{color:#e2e8f0!important}
body[data-theme="dark"] .modal-box p{color:#94a3b8!important}
body[data-theme="dark"] .modal-box .close{background:#334155!important;border-color:#475569!important;color:#e2e8f0!important}
body[data-theme="dark"] table.tbl{border-color:#475569!important;color:#cbd5e1!important}
body[data-theme="dark"] table.tbl th,body[data-theme="dark"] table.tbl td{border-color:#475569!important;background:#1a2332!important}
body[data-theme="dark"] table.tbl th{background:#1e293b!important;color:#94a3b8!important}
body[data-theme="dark"] table.tbl tr.cur td{background:#1e3a5f!important}
body[data-theme="dark"] .sum-item{background:#1a2332!important;border-left-color:#475569!important;color:#cbd5e1!important}
body[data-theme="dark"] .sum-item:hover{background:#2a3a52!important}
body[data-theme="dark"] #summaryPop{background:#1e293b!important;border-color:#475569!important}
body[data-theme="dark"] .exp-opt{background:#1e293b!important;border-color:#475569!important;color:#cbd5e1!important}
body[data-theme="dark"] code{background:#334155!important;color:#e2e8f0!important}
body[data-theme="dark"] .ver{color:#64748b!important}
body[data-theme="dark"] .rules ul{color:#cbd5e1!important}
body[data-theme="dark"] .notes{background:#2a250f!important;border-color:#6b5b1f!important;color:#fbbf24!important}
body[data-theme="dark"] #progBar{background:#334155!important}
body[data-theme="dark"] #fileBanner{background:#2d1e1e!important;border-color:#7f1d1d!important;color:#fca5a5!important}
body[data-theme="dark"] #fileBanner.warn{background:#1e3a5f!important;border-color:#1e40af!important;color:#93c5fd!important}
body[data-theme="dark"] body,body[data-theme="dark"] html,body[data-theme="dark"] .app{background:#0f172a!important}
body[data-theme="dark"] #__fsHint{background:rgba(15,23,42,.9)!important}
#btnTheme{font-size:14px;padding:3px 7px!important;line-height:1;transition:transform .25s;background:#fff;border:1px solid #c0c0c0;border-radius:5px;cursor:pointer}
#btnTheme:hover{transform:rotate(20deg)}
body[data-theme="dark"] #btnTheme{background:#1e293b!important;border-color:#475569!important}
'''

html = html.replace('</style>', DARK_CSS + '\n</style>', 1)
print('[OK] 深色 CSS 插入完成')

# -------- 2. 在工具栏加 🌓 按钮 --------
old_toolbar_end = '''<button class="tb-btn" id="btnAISettings" title="AI 转写设置（API地址、密钥、方言字典）">⚙️</button>
    <span id="aiStatus" class="ai-status off" title="AI API 未配置">AI 未配置</span>
    <span id="fileInfo"></span>'''

new_toolbar_end = '''<button class="tb-btn" id="btnAISettings" title="AI 转写设置（API地址、密钥、方言字典）">⚙️</button>
    <button class="tb-sep" style="width:0;height:18px"></button>
    <button class="tb-btn" id="btnTheme" title="切换深色/浅色模式 (T)">🌓</button>
    <span id="themeLabel" class="tb-label" style="cursor:pointer" onclick="toggleTheme()" title="切换主题">浅色</span>
    <span id="aiStatus" class="ai-status off" title="AI API 未配置">AI 未配置</span>
    <span id="fileInfo"></span>'''

if old_toolbar_end in html:
    html = html.replace(old_toolbar_end, new_toolbar_end, 1)
    print('[OK] 工具栏按钮插入完成')
else:
    print('[WARN] 工具栏按钮定位失败，跳过')

# -------- 3. 在 loadAISettings() 调用后加主题逻辑 --------
old_init = """$('#verText').textContent='版本 '+APP_VERSION;
loadSettings();
loadAISettings();"""

new_init = """$('#verText').textContent='版本 '+APP_VERSION;
loadSettings();
loadAISettings();

// ---------- 深色模式 ----------
const THEME_KEY='tgqa_theme_v1';
function applyTheme(theme){
  document.body.setAttribute('data-theme',theme);
  const lab=$('#themeLabel');
  if(lab){lab.textContent=theme==='dark'?'深色':'浅色';}
  const btn=$('#btnTheme');
  if(btn){btn.textContent=theme==='dark'?'☀️':'🌓';btn.title=theme==='dark'?'切换到浅色 (T)':'切换到深色 (T)';}
}
function toggleTheme(){
  const cur=document.body.getAttribute('data-theme')||'light';
  const nxt=cur==='dark'?'light':'dark';
  applyTheme(nxt);
  localStorage.setItem(THEME_KEY,nxt);
}
function initTheme(){
  let saved=localStorage.getItem(THEME_KEY);
  if(!saved){
    saved=window.matchMedia?.('(prefers-color-scheme: dark)').matches?'dark':'light';
  }
  applyTheme(saved||'light');
}
document.addEventListener('keydown',e=>{
  if(e.key.toLowerCase()==='t'&&!isTyping(e.target)){e.preventDefault();toggleTheme();}
});
initTheme();"""

html = html.replace(old_init, new_init, 1)
print('[OK] 主题 JS 逻辑插入完成')

# 写回
with open(HTML_PATH, 'w', encoding='utf-8') as f:
    f.write(html)
print(f'\n[完成] 已写入 {len(html):,} 字符')
