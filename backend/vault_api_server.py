#!/usr/bin/env python3
"""
خادم الخزنة الذكي - Vault API Server
يوفر REST API للوحة التحكم: تصفح، بحث، كتابة، تصدير
"""
import os, sys, json, re, subprocess, shutil, time
from datetime import datetime, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

VAULT_PATH = os.environ.get("VAULT_PATH", os.path.expanduser("~/Documents/Obsidian Vault"))
EXPORTS_DIR = os.environ.get("EXPORTS_DIR", os.path.expanduser("~/Desktop/تصدير_الخزنة"))
PORT = int(os.environ.get("PORT", "8777"))
os.makedirs(EXPORTS_DIR, exist_ok=True)

# ─── Utilities ───────────────────────────────────────

def get_word_count(content):
    if content.startswith('---'):
        parts = content.split('---', 2)
        content = parts[2] if len(parts) >= 3 else content
    return len(re.findall(r'\w+', content))

def format_size(size_bytes):
    if size_bytes < 1024: return f"{size_bytes} بایت"
    elif size_bytes < 1024 * 1024: return f"{size_bytes / 1024:.1f} ك.ب"
    else: return f"{size_bytes / (1024 * 1024):.1f} م.ب"

def get_folder_tree():
    """Build a folder tree structure for dropdown menus."""
    tree = {"name": "الخزنة", "path": "", "children": []}
    
    for root, dirs, files in os.walk(VAULT_PATH):
        if '.obsidian' in root or '.git' in root:
            continue
        rel = os.path.relpath(root, VAULT_PATH)
        if rel == '.': rel = ''
        
        parts = rel.split(os.sep) if rel else []
        node = tree
        for part in parts:
            # Find or create child
            found = None
            for child in node["children"]:
                if child["name"] == part and child.get("type") == "folder":
                    found = child
                    break
            if found is None:
                child_path = os.path.join(node["path"], part) if node["path"] else part
                found = {"name": part, "path": child_path, "type": "folder", "children": []}
                node["children"].append(found)
            node = found
        
        # Add markdown files as children
        for f in sorted(files):
            if f.endswith('.md') and not f.startswith('.'):
                fp = os.path.join(rel, f) if rel else f
                node["children"].append({"name": f, "path": fp, "type": "file"})
    
    return tree

def scan_vault():
    stats = {"total_files": 0, "md_files": 0, "pdf_files": 0, "docx_files": 0, "other_files": 0,
             "total_words_thesis": 0, "total_words_vault": 0, "vault_size_bytes": 0}
    all_files = []
    today = datetime.now().date()
    days_range = [today - timedelta(days=i) for i in range(14)]
    daily_activity = {day.strftime('%Y-%m-%d'): 0 for day in days_range}
    
    for root, dirs, files in os.walk(VAULT_PATH):
        if '.obsidian' in root or '.git' in root: continue
        for fname in files:
            if fname.startswith('.'): continue
            fp = os.path.join(root, fname)
            try:
                st = os.stat(fp)
                stats["total_files"] += 1
                stats["vault_size_bytes"] += st.st_size
                
                rel = os.path.relpath(fp, VAULT_PATH)
                category = "أخرى"
                if rel.startswith("الرسالة"): category = "الرسالة"
                elif rel.startswith("_البوح"): category = "البوح"
                elif rel.startswith("_النظام"): category = "النظام"
                elif rel.startswith("الأرشيف_الشخصي"): category = "الأرشيف الشخصي"
                elif "فرعي" in root: category = "مرفقات فرعية"
                
                ext = os.path.splitext(fname)[1].lower()
                wc = 0
                if ext == '.md':
                    stats["md_files"] += 1
                    with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
                        wc = get_word_count(f.read())
                    stats["total_words_vault"] += wc
                    if category == "الرسالة": stats["total_words_thesis"] += wc
                elif ext == '.pdf': stats["pdf_files"] += 1
                elif ext in ['.docx', '.doc']: stats["docx_files"] += 1
                else: stats["other_files"] += 1
                
                mdate = datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d')
                if mdate in daily_activity: daily_activity[mdate] += 1
                
                all_files.append({
                    "name": fname, "rel_path": rel, "category": category, "ext": ext[1:] if ext else "unknown",
                    "size_bytes": st.st_size, "size_formatted": format_size(st.st_size),
                    "mtime": datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M'),
                    "mdate": mdate, "words": wc
                })
            except: continue
    
    all_files.sort(key=lambda x: x["mtime"], reverse=True)
    stats["vault_size_formatted"] = format_size(stats["vault_size_bytes"])
    
    activity_chart = []
    for day in reversed(days_range):
        ds = day.strftime('%Y-%m-%d')
        dn = {"Mon": "الإثنين", "Tue": "الثلاثاء", "Wed": "الأربعاء", "Thu": "الخميس",
              "Fri": "الجمعة", "Sat": "السبت", "Sun": "الأحد"}.get(day.strftime('%a'), day.strftime('%a'))
        activity_chart.append({"date": ds, "day": dn, "count": daily_activity[ds]})
    
    return {"stats": stats, "all_files": all_files,
            "activity_chart": activity_chart,
            "last_generated": datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

def read_file_content(rel_path):
    fp = os.path.join(VAULT_PATH, rel_path)
    if not os.path.exists(fp): return None
    with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()

def write_file_content(rel_path, content, append=False):
    """Write or append content to a file in the vault."""
    fp = os.path.join(VAULT_PATH, rel_path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    mode = 'a' if append else 'w'
    with open(fp, mode, encoding='utf-8') as f:
        f.write(content)
    return True

def search_vault(query):
    results = []
    for root, dirs, files in os.walk(VAULT_PATH):
        if '.obsidian' in root: continue
        for fname in files:
            if fname.startswith('.') or not fname.endswith('.md'): continue
            fp = os.path.join(root, fname)
            try:
                with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                if query.lower() in content.lower() or query.lower() in fname.lower():
                    rel = os.path.relpath(fp, VAULT_PATH)
                    # Find matching snippets
                    idx = content.lower().find(query.lower())
                    snippet = content[max(0,idx-60):idx+len(query)+60] if idx >= 0 else content[:120]
                    results.append({
                        "name": fname, "rel_path": rel,
                        "snippet": snippet.replace('\n', ' '),
                        "size": len(content)
                    })
            except: continue
    return results[:30]

def export_file(rel_path, format_type):
    fp = os.path.join(VAULT_PATH, rel_path)
    base = os.path.splitext(os.path.basename(fp))[0]
    out = os.path.join(EXPORTS_DIR, f"{base}.{format_type}")
    
    if format_type == 'docx':
        r = subprocess.run(["pandoc", fp, "-f", "markdown-auto_identifiers", "-t", "docx", "-o", out],
                          capture_output=True, text=True, timeout=60)
    else:
        r = subprocess.run(["pandoc", fp, "-f", "markdown-auto_identifiers", "-t", "pdf", "-o", out],
                          capture_output=True, text=True, timeout=120)
    
    return {"ok": r.returncode == 0, "output": out if r.returncode == 0 else None, "error": r.stderr[:200] if r.returncode != 0 else None}

# ─── HTTP Server ─────────────────────────────────────

class VaultAPI(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
    
    def _json(self, data, status=200):
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()
    
    def do_GET(self):
        p = urlparse(self.path)
        qs = parse_qs(p.query)
        
        if p.path == "/api/status":
            self._json({"status": "online", "vault": VAULT_PATH})
        elif p.path == "/api/vault-scan":
            self._json(scan_vault())
        elif p.path == "/api/folders":
            self._json(get_folder_tree())
        elif p.path == "/api/file-content":
            fp = qs.get("path", [""])[0]
            content = read_file_content(unquote(fp))
            if content is not None:
                self._json({"path": fp, "content": content})
            else:
                self._json({"error": "File not found"}, 404)
        elif p.path == "/api/search":
            q = qs.get("q", [""])[0]
            self._json(search_vault(q))
        elif p.path == "/":
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            # Serve dashboard HTML
            html_path = "/Users/ZAHER/Library/CloudStorage/GoogleDrive-zaheralnjjar@gmail.com/ملفاتي/لوحة_تحكم_الخزنة.html"
            with open(html_path, 'r', encoding='utf-8') as f:
                self.wfile.write(f.read().encode('utf-8'))
        else:
            self._json({"error": "Not found"}, 404)
    
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode('utf-8')
        
        try:
            data = json.loads(body) if body else {}
        except:
            data = {}
        
        p = urlparse(self.path)
        
        if p.path == "/api/write-file":
            path = data.get("path", "")
            content = data.get("content", "")
            append = data.get("append", False)
            timestamp = data.get("add_timestamp", False)
            
            if timestamp and append:
                ts = datetime.now().strftime("\n\n---\n**%Y-%m-%d %H:%M** — ملاحظة سريعة:\n\n")
                content = ts + content
            elif timestamp:
                ts = datetime.now().strftime("\n\n---\n**%Y-%m-%d %H:%M**\n\n")
                content = ts + content + "\n"
            
            try:
                write_file_content(path, content, append=append)
                self._json({"ok": True, "path": path, "action": "append" if append else "write"})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 500)
        
        elif p.path == "/api/export":
            files = data.get("files", [])
            fmt = data.get("format", "docx")
            results = [export_file(f, fmt) for f in files]
            self._json({"results": results, "dir": EXPORTS_DIR})
        
        else:
            self._json({"error": "Not found"}, 404)

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", PORT), VaultAPI)
    print(f"🚀 Vault API running on http://127.0.0.1:{PORT}")
    server.serve_forever()
