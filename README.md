# Obsidian Vault Dashboard — مركز قيادة الخزنة

لوحة تحكم تفاعلية (Dashboard) لخزنة Obsidian باللغة العربية — تصفّح، ابحث، عدّل، أضف ملاحظات، وصدّر ملفاتك مباشرة.

## 🎯 الميزات

- 📊 **إحصائيات حية** — عدد الكلمات، الملفات، المرفقات، حجم الخزنة
- 🔍 **بحث فوري** — في أسماء ومحتوى ملفات الماركداون
- ✍️ **إضافة سريعة** — اكتب ملاحظة واحفظها مباشرة في أي ملف بالخزنة (append أو ملف جديد)
- 👁️ **معاينة الملفات** — شاهد محتوى أي ملف بنقرة واحدة
- 📥 **تصدير** — Word (docx) أو PDF بنقرة واحدة
- 📁 **قائمة منسدلة** — بكل مجلدات الخزنة لاختيار مسار الحفظ
- 🟢 **مؤشر مزامنة** — مع Google Drive
- 🌐 **RTL كامل** — واجهة عربية بالكامل بخط Tajawal

## 🏗️ البنية

```
vault-dashboard/
├── frontend/
│   └── index.html          ← لوحة التحكم (HTML/CSS/JS - يُنشر على Vercel)
├── backend/
│   └── vault_api_server.py ← خادم REST API محلي (يعمل على جهازك فقط)
├── scripts/
│   └── build_dashboard.py  ← أداة مساعدة لتوليد نسخة ثابتة
├── vercel.json             ← إعدادات Vercel
├── .gitignore
├── .env.example
└── README.md
```

## 🚀 التشغيل

### 1. تشغيل الخادم المحلي (مطلوب)

```bash
cd backend
python3 vault_api_server.py
```

الخادم يعمل على `http://127.0.0.1:8777`

### 2. فتح لوحة التحكم

**من Vercel (بعد النشر):**
```
https://your-project.vercel.app
```

**محلياً:**
```bash
open http://127.0.0.1:8777
```

> ⚠️ **ملاحظة**: الخادم المحلي يجب أن يعمل على جهازك لأن اللوحة تتصل به لقراءة وكتابة ملفات الخزنة.

### 3. بدء تشغيل الخادم تلقائياً (macOS)

```bash
# نسخ launch agent
cp scripts/com.vault.dashboard.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.vault.dashboard.plist
```

## 🛠️ المتطلبات

- Python 3.9+
- pandoc (للتصدير): `brew install pandoc`
- Obsidian vault على Google Drive أو محلياً

## 📦 النشر على Vercel

1. ارفع المشروع على GitHub
2. اربطه بـ Vercel
3. الواجهة ستعمل مباشرة — لكن الخادم المحلي ضروري للاتصال بالخزنة

## 📝 ترخيص

MIT — محمد زاهر النجار
