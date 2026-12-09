<div align="center">
  <img src="../assets/logo.svg" width="84" height="84" alt="PowerCode Logo" />
  <h1>PowerCode</h1>
  <p><strong>مجموعة الأدوات الهندسية البصرية لـ Google Antigravity</strong></p>
  <p>
    <a href="https://github.com/MosabSoft/powercode/releases"><img src="https://img.shields.io/badge/version-v1.0.0-6366f1?style=flat-square" alt="Version v1.0.0" /></a>
    <a href="../LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-34d399?style=flat-square" alt="Apache 2.0 License" /></a>
    <img src="https://img.shields.io/badge/languages-10%20UI%20Languages-38bdf8?style=flat-square" alt="10 UI Languages" />
    <img src="https://img.shields.io/badge/AST-Local%200%20Tokens-818cf8?style=flat-square" alt="Local AST" />
  </p>
  <p>
    <a href="../README.md">English</a> ·
    <strong>العربية</strong> ·
    <a href="README.es.md">Español</a>
  </p>
</div>

إضافة **PowerCode** (`dev-powerpack`) هي بيئة هندسية متكاملة تعمل محلياً أولاً داخل **Google Antigravity**، تجمع بين استكشاف البنية عبر AST، تجميع السياق المركز، توليد مخططات SVG التفاعلية، مراجعة الكود من التعقيد الزائد، وقواعد التطوير التلقائية بـ **10 لغات** مع دعم كامل للغة العربية (`RTL`).

---

## الميزات وطريقة تشغيل كل أداة

| الأداة / المهارة | طريقة التشغيل | هل تحتاج استدعاءً يدوياً؟ | الوظيفة |
|---|---|---|---|
| **خريطة البنية (`graphify-map`)** | مهارة تلقائية + واجهة محلية (0 توكن) | اختياري (تعمل تلقائياً بالشات أو عبر **الخريطة ← بناء**) | تحليل الكود محلياً بـ Tree-sitter AST وبناء شبكة التبعيات والمحاور (`God Hubs`). |
| **مُجمّع السياق (`Context Packer`)** | يدوي من الواجهة فقط (0 توكن) | نعم (تبويب **السياق**) | تجميع ملفات مختارة + `GRAPH_REPORT.md` + علاقات العقدة مع عداد `~Tokens` حي. |
| **المخططات التفاعلية (`archify-diagrams`)** | مهارة تلقائية + عارض محلي | تلقائي عند طلب مخطط، أو عبر مسودة تبويب **المخططات** | توليد رسوم SVG تفاعلية قابلة للتكبير والتصدير (`archify-out/*.html`). |
| **الفحص والتقرير (`ponytail-review`)** | مهارة تلقائية + تبويب الفحص | تلقائي عند مراجعة التعقيد، أو عبر مسودة **الفحص والتقرير** | رصد التعقيد والكود الميت دون المساس بالتحقق والأمان، مع عرض `GRAPH_REPORT.md`. |
| **ضغط التوثيق (`caveman-compress`)** | مهارة تلقائية (ملفات `.md` فقط) | تلقائي عند طلب تقليص المستندات | تقليص ملفات التوثيق وRAG بنسبة 40–58% دون لمس الكود المصدري. |
| **الحارس التلقائي (`AGENTS.md`)** | قاعدة دائمة (`Rule`) | لا (تعمل تلقائياً بالخلفية دائماً) | فرض كتابة كود نظيف ومباشر في كل تعديل يقوم به الوكيل. |

> **حماية الإرسال الآمن:** لا ترسل الواجهة أي أمر للشات تلقائياً. أي إجراء يفتح **نافذة مسودة قابلة للتعديل** تتيح لك **النسخ**، أو **الإرفاق كسياق صامت**، أو **الإرسال للشات**.

---

## لقطات الشاشة

| الدليل التفاعلي والأنماط الزجاجية | خريطة البنية المحلية (AST) |
|---|---|
| ![Guide](../assets/screenshots/guide.jpg) | ![Map](../assets/screenshots/map.jpg) |

| مُجمّع السياق والبرومبت | الفحص والتقرير المعماري |
|---|---|
| ![Context](../assets/screenshots/context.jpg) | ![Audit](../assets/screenshots/audit.png) |

<details>
<summary>المزيد من اللقطات (مخططات Archify والواجهة العربية RTL)</summary>

| المخططات التفاعلية | الدليل بالعربية (RTL) | الفحص والتقرير بالعربية |
|---|---|---|
| ![Diagrams](../assets/screenshots/diagrams.jpg) | ![Arabic Guide](../assets/screenshots/guide-ar.png) | ![Arabic Audit](../assets/screenshots/audit-ar.png) |

</details>

---

## التثبيت في خطوة واحدة

### المتطلبات
- **Python 3.10+**
- **Node.js 18+** *(اختياري — مطلوب فقط لتصيير مخططات Archify التفاعلية)*

### ويندوز (PowerShell)
```powershell
git clone https://github.com/MosabSoft/powercode "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack"
cd "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack"
.\install.ps1
```

### macOS / Linux
```bash
git clone https://github.com/MosabSoft/powercode ~/.gemini/config/plugins/dev-powerpack
cd ~/.gemini/config/plugins/dev-powerpack
chmod +x install.sh && ./install.sh
```

بعد ذلك أعد تحميل **Google Antigravity** لتفعيل خادمي MCP (`graphify` و`graphify_ui`).

---

## اختصارات لوحة المفاتيح

- `1` – `5`: التنقل بين التبويبات (الدليل، الخريطة، السياق، المخططات، الفحص والتقرير)
- `/`: التركيز الفوري على مربع البحث (في الخريطة أو السياق)
- `Esc`: إغلاق النوافذ المنبثقة أو لوحة الفاحص أو وضع التركيز

---

## الترخيص والحقوق
مرخّصة بموجب رخصة **Apache License 2.0** — راجع [LICENSE](../LICENSE) و[NOTICE](../NOTICE) للاطلاع على حقوق الطرف الثالث الكاملة.
