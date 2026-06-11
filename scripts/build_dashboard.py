#!/usr/bin/env python3
"""
أداة مساعدة: توليد نسخة HTML ثابتة من لوحة التحكم
للاستخدام المحلي بدون الحاجة للخادم
"""
import json

OUTPUT = "frontend/index.html"

HTML = open("frontend/index.html", "r", encoding="utf-8").read()

# هذا الملف للرجوع إليه - التوليد يتم عبر vault_api_server.py مباشرة
print("✅ Dashboard builder ready")
print("   Run: python3 backend/vault_api_server.py")
print("   Then open: http://127.0.0.1:8777")
