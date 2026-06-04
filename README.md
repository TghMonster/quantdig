# QuantDig 🔍📈

> **AI Research Assistant for Quantitative Trading & Finance**
>
> *Ask questions. Find papers. Discover alpha. Bring your own API key.*

---

## 🎯 The Mission

**Quantitative finance research is locked behind paywalls, complex jargon, and scattered across thousands of papers.**

Most retail traders and students never discover the strategies that actually work — because they can't find them, can't understand them, and can't afford the tools that do.

**QuantDig is here to change that.**

We built an open-source AI research engine that helps ANYONE — from curious beginners to professional quants — search, summarize, and understand quantitative trading research in seconds. All you need is your own LLM API key (OpenAI, Anthropic, or any provider). No subscription. No paywall. Forever free.

> *"Knowledge about financial markets should be free. The tools to access it should be too."*

---

## 🧠 What Makes QuantDig Different?

| Feature | QuantDig | Other Tools |
|---------|----------|-------------|
| 🔓 Open Source | ✅ Yes | ❌ Most are paid |
| 🔑 Bring Your Own Key | ✅ You control costs | ❌ Locked subscriptions |
| 📊 Quant-Specific Prompts | ✅ Skills.md templates | ❌ Generic AI search |
| 📄 Paper Summarization | ✅ Auto-summary + strategy extraction | ❌ Manual reading |
| 🌐 Multi-Source | ✅ ArXiv + Semantic Scholar + SSRN | ❌ Single source |
| 🖥️ CLI + Web UI | ✅ Both | ❌ Usually one |

---

## 🚀 Quick Start (30 Seconds)

### 1. Install from source
```bash
git clone https://github.com/quantdig/quantdig.git
cd quantdig
pip install .
```

### 2. Set your API key
```bash
export OPENAI_API_KEY="sk-..."
# or
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 3. Start searching
```bash
quantdig search "pairs trading machine learning 2024"
```

### 4. (Optional) Launch API server
```bash
quantdig web
# Open http://localhost:8000/docs
```

The Next.js frontend lives in `frontend/` and can be run separately with
`npm install && npm run dev`, or together with the backend using Docker Compose.
Docker Compose binds both services to `127.0.0.1` by default. Put an
authenticated reverse proxy in front of the API before exposing it publicly.

---

## 💡 What Can You Ask QuantDig?

- **"What are the latest papers on momentum factor in cryptocurrency markets?"**
- **"Summarize the top 5 papers about volatility prediction using deep learning"**
- **"Find papers that propose pairs trading strategies with reinforcement learning"**
- **"Extract the trading rules from this paper: [URL]"**
- **"What are the research gaps in market microstructure literature?"**

---

## 🏗️ How It Works (Simple Explanation)

```
You ask a question
        ↓
QuantDig searches ArXiv, Semantic Scholar, and SSRN
        ↓
Finds the most relevant papers
        ↓
Sends paper content to YOUR LLM API key (you control cost)
        ↓
QuantDig's Skills.md templates guide the AI to extract:
  • Paper summary (3 bullet points)
  • Trading strategy (if any)
  • Backtest implementation checklist
  • Research gaps & follow-up ideas
        ↓
You get structured, actionable results
```

---

## 📂 Project Structure

```
quantdig/
├── backend/           # Python FastAPI server
│   ├── main.py        # API entry point
│   ├── scrapers/      # Paper source connectors
│   ├── llm/           # LLM client & prompt templates
│   └── models/        # Data models
├── cli/               # Command-line interface
├── frontend/          # Web UI (Next.js)
├── skills.md          # AI prompt templates
└── README.md          # You are here!
```

---

## 🎓 Skills.md — The Secret Sauce

QuantDig uses **Skills.md** — a set of carefully crafted prompt templates that teach the AI how to think like a quant researcher. This is what makes QuantDig better than just asking ChatGPT directly.

```yaml
skills:
  quant_researcher:
    role: "You are a quantitative finance researcher at a top hedge fund"
    capabilities:
      - paper_summary: "Summarize in 3 bullets: strategy, methodology, key results"
      - strategy_extraction: "Extract trading rules as pseudo-code"
      - backtest_checklist: "List steps to implement and backtest this strategy"
      - literature_gap: "What research questions are still unanswered?"
```

**You can customize these prompts** to match your trading style, asset class, or research focus.

---

## 🤝 Who Is This For?

| You are... | QuantDig helps you... |
|------------|----------------------|
| 🎓 **Student** | Find papers for your thesis, understand complex strategies |
| 📊 **Retail Trader** | Discover strategies backed by academic research |
| 🧪 **Quant Researcher** | Stay updated on latest papers, extract ideas faster |
| 💻 **Algo Developer** | Get pseudo-code from papers to implement strategies |
| 🏦 **Fund Analyst** | Research literature for new alpha sources |

---

## 🔒 Privacy & Cost

- **Your API key never touches our servers** — it stays on your machine
- **You pay only for what you use** — no markup, no hidden fees
- **No data collection** — we don't track what you search
- **No account required** — just install and go

---

## 📦 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+, FastAPI |
| LLM Integration | LiteLLM (OpenAI, Anthropic, Groq, Ollama) |
| Frontend | Next.js, React, TailwindCSS |
| Paper Sources | ArXiv API, Semantic Scholar API, SSRN |
| Database | SQLite (local), PostgreSQL (optional) |
| CLI | Typer / Click |

---

## 🗺️ Roadmap

- [x] **v0.1** — CLI search + ArXiv scraping + AI summary
- [ ] **v0.2** — Web UI (search + results + paper detail)
- [ ] **v0.3** — Multi-source (SSRN, Semantic Scholar)
- [ ] **v0.4** — Strategy extraction + pseudo-code generation
- [ ] **v0.5** — PDF upload + custom prompt templates
- [ ] **v1.0** — Docker deploy + community prompt marketplace

---

## 🌍 Contribute

QuantDig is open source and built for the community. We welcome:

- 🐛 Bug reports & feature requests
- 📝 New prompt templates (Skills.md)
- 🔌 New paper source connectors
- 🎨 UI/UX improvements
- 📖 Documentation translations

Check [CONTRIBUTING.md](CONTRIBUTING.md) to get started!

---

## 📜 License

MIT — Free forever. Use it, modify it, share it.

---

## ⭐ Star History

If QuantDig helps you discover your next trading idea, consider giving us a star ⭐ — it helps others find this tool!

---

## 📞 Contact & Community

- GitHub Issues: Bug reports & feature requests
- Discussions: Share your prompt templates & strategies
- Twitter/X: `@quantdig`

---

## 🔍 Frequently Asked Questions

<details>
<summary><b>Q: Do I need to pay anything?</b></summary>
No. QuantDig is 100% free and open source. You only pay your LLM provider (OpenAI/Anthropic) for API usage — typically $0.01-0.10 per search.
</details>

<details>
<summary><b>Q: What if I don't have an API key?</b></summary>
You can use Ollama (local LLM) for free, or get an OpenAI API key at platform.openai.com.
</details>

<details>
<summary><b>Q: What paper sources does QuantDig search?</b></summary>
Currently: ArXiv (quantitative finance, computational finance, statistical finance), Semantic Scholar, and SSRN. More sources coming soon.
</details>

<details>
<summary><b>Q: Can I use this for non-finance research?</b></summary>
QuantDig is optimized for quantitative finance, but you can customize the Skills.md prompts for any research domain.
</details>

<details>
<summary><b>Q: How is this different from asking ChatGPT directly?</b></summary>
ChatGPT doesn't search academic papers in real-time and doesn't have quant-specific prompt optimization. QuantDig combines live paper search with specialized AI prompts.
</details>

---

## 🇮🇩 Bahasa Indonesia

### Apa itu QuantDig?

QuantDig adalah mesin riset AI open-source untuk penelitian trading kuantitatif. Cukup bawa API key LLM kamu sendiri (OpenAI / Anthropic / Groq), dan QuantDig akan mencari, merangkum, dan mengekstrak strategi trading dari ribuan paper akademik — GRATIS selamanya.

### Kenapa QuantDig dibuat?

Karena riset quantitative finance sulit diakses: paper berbayar, bahasa rumit, dan tools mahal. QuantDig mendemokratisasi akses ke pengetahuan pasar finansial untuk semua orang — dari mahasiswa sampai trader profesional.

### Cara pakai (30 detik):
```bash
pip install .
export OPENAI_API_KEY="sk-..."
quantdig search "strategi pairs trading dengan machine learning"
```

---

<p align="center">
  <b>Made with ❤️ for the quant community</b><br>
  <sub>Democratizing quantitative finance research, one paper at a time</sub>
</p>
