<!-- Save as README.md in a public repo named exactly: architjoke/architjoke -->

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,60:0f766e,100:00c2a8&height=190&section=header&text=Archit%20Gupta&fontColor=ffffff&fontSize=50&fontAlignY=38&desc=AI%20Engineer%20%C2%B7%20Backend%20%C2%B7%20Product%20Builder&descSize=18&descAlignY=58" alt="Archit Gupta" />

<a href="https://github.com/architjoke">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=18&duration=3000&pause=1000&color=00C2A8&center=true&vCenter=true&width=700&lines=Shipping+AI-powered+products+end+to+end;FastAPI+%C2%B7+Node%2FTypeScript+%C2%B7+PostgreSQL+%C2%B7+PyTorch;AI+Engineer+Intern+%40+MSG+Technologies;Open+to+SDE+%2F+AI+Engineer+roles+in+India" alt="Typing SVG" />
</a>

<br/><br/>

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/archit-gupta-41379b293)
[![Email](https://img.shields.io/badge/Email-0f172a?style=for-the-badge&logo=gmail&logoColor=00c2a8)](mailto:architgupta147@gmail.com)
[![LeetCode](https://img.shields.io/badge/LeetCode-0f172a?style=for-the-badge&logo=leetcode&logoColor=FFA116)](https://leetcode.com/u/architgupta147/)
![Profile views](https://komarev.com/ghpvc/?username=architjoke&style=for-the-badge&color=00c2a8&label=PROFILE+VIEWS)

</div>

<br/>

<div align="center">

<img src="./assets/stats-strip.svg" alt="15+ backend modules, 250+ LeetCode problems, 5+ national hackathons, 8.8 CGPA, 20+ AI certifications" width="100%" />

</div>

---:|:---:|:---:|:---:|:---:|
| backend modules in one client platform | of 2,600+ teams, Unstoppable Hackathon | pan-India, RIDEhack '24 & '25 | CGPA, B.Tech CSE '27 | AI certifications |

</div>

---

## 👋 About

I build backends and put AI inside real products. At **MSG Technologies** I'm an AI Engineer Intern working on client systems end to end: schema design, REST APIs, document-processing pipelines, ML features, and production code that goes through PRs into live projects. Before that I built ML and computer-vision projects, and I do hackathons for fun.

I work AI-native: **Cursor**, **Claude** and friends do the typing, but I own the architecture, the tests and every diff that gets merged.

## 🔥 Currently Building

### 🏭 PPAP Automation Platform &nbsp;·&nbsp; *MSG Technologies, built from scratch*

Turns vector-PDF engineering drawings into ready-to-submit PPAP documents.

```mermaid
flowchart LR
    A["📄 Vector PDF<br/>drawing"] --> B["🔍 Layout<br/>analysis"]
    B --> C["📐 Extract dimensions,<br/>GD&T, notes"]
    C --> D["⚖️ ISO 286 / 2768<br/>tolerance parsing"]
    D --> E["🎈 Balloon every<br/>feature"]
    E --> F["📑 Dimensional report<br/>+ Excel / PDF templates"]
```

- **Architecture:** FastAPI + PostgreSQL + S3 modular monolith with **15+ business modules**
- **Security & multi-tenancy:** row-level security, role-based permissions, audit trail, virus-scanned uploads
- **Async work:** PostgreSQL-backed background job queue, with hooks for self-hosted ML models
- **Quality:** integration and end-to-end test coverage on the extraction and ballooning pipeline

## 📌 Featured Projects

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🎓 CMA Assessment Engine</h3>
      <sub><b>Question bank + mock-test system · US CMA SaaS platform · MSG Technologies</b></sub>
      <p>The practice and exam backbone of a SaaS learning platform built from scratch for a client.</p>
      <ul>
        <li>Question bank mapped to Part → Subject → Topic → Subtopic, with difficulty, explanations and conceptual, numerical and case-linked MCQs</li>
        <li>Practice mode with filters, instant feedback, bookmarks and full attempt history</li>
        <li>Timed mock exams with a timer, mark-for-review, randomization and <b>auto-submit</b></li>
        <li><b>Server-side scoring</b> and idempotent submission, so retries never double-score</li>
      </ul>
      <sub><code>Node.js</code> <code>TypeScript</code> <code>Express</code> <code>PostgreSQL</code> <code>REST</code></sub>
    </td>
    <td width="50%" valign="top">
      <h3>🛣️ AI Road Inspection System</h3>
      <sub><b>Computer vision + GIS · Team project</b></sub>
      <p>Municipal platform that finds cracks and potholes, proves repairs happened, and prioritises what to fix first.</p>
      <ul>
        <li><b>YOLOv8</b> detection on RDD2022 classes (longitudinal, transverse and alligator cracks, potholes)</li>
        <li>OpenCV <b>ORB + RANSAC</b> alignment and <b>SSIM</b> before/after repair verification</li>
        <li>Live camera + GPS field capture, GIS dashboards, severity and priority scoring</li>
        <li>PDF, Excel and CSV inspection report export</li>
      </ul>
      <sub><code>Flask</code> <code>YOLOv8</code> <code>OpenCV</code> <code>PostGIS</code> <code>Leaflet.js</code> · <a href="https://github.com/MSG-Technologies/AI-Road-Inspection"><b>Repo →</b></a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🎨 DCGAN Fashion Generator</h3>
      <sub><b>Generative deep learning</b></sub>
      <p>A DCGAN built from scratch that synthesises Fashion-MNIST items, with training you can actually watch.</p>
      <ul>
        <li>Custom Generator and Discriminator with convolutional layers and batch normalization</li>
        <li>Hand-written training loops for stable adversarial training</li>
        <li>Automated GIF pipeline that shows the model learning epoch by epoch</li>
      </ul>
      <sub><code>TensorFlow</code> <code>Keras</code> <code>Matplotlib</code> · <a href="https://github.com/architjoke/DCGAN"><b>Repo →</b></a></sub>
    </td>
    <td width="50%" valign="top">
      <h3>🌍 ImpactSense: Earthquake Impact Prediction</h3>
      <sub><b>ML pipeline · Infosys Springboard</b></sub>
      <p>Predicts the impact of earthquakes from seismic data to support disaster assessment, served as an app.</p>
      <ul>
        <li>Preprocessing and feature engineering on messy seismic datasets</li>
        <li>Tuned ensemble of <b>Random Forest, XGBoost and Decision Trees</b></li>
        <li>Hyperparameter tuning and model evaluation end to end</li>
      </ul>
      <sub><code>Scikit-learn</code> <code>XGBoost</code> <code>Pandas</code> · <a href="https://github.com/architjoke/earthquake-impact-app"><b>Repo →</b></a></sub>
    </td>
  </tr>
</table>

<details>
<summary><b>🧩 How a mock test moves through the CMA Assessment Engine</b></summary>
<br/>

```mermaid
stateDiagram-v2
    [*] --> NotStarted
    NotStarted --> InProgress: student starts test
    InProgress --> Submitted: submit or timer expires (auto-submit)
    Submitted --> Scored: server-side scoring
    Scored --> Reviewed: answers, explanations, topic-wise analysis
    Reviewed --> [*]
```

</details>

**More builds:** 🤖 **Ace-Agent**, a job-application automation agent &nbsp;·&nbsp; 💬 **Another U**, a privacy-first avatar social platform backend with real-time WebSocket voice &nbsp;·&nbsp; ⚡ **CarbonX**, a 24-hour hackathon MVP in a stack I'd never touched before

## 🤖 AI-Native Workflow

I don't just use AI tools, I run a workflow around them.

<div align="center">

![Cursor](https://img.shields.io/badge/Cursor-000000?style=for-the-badge&logo=cursor&logoColor=white)
![Claude](https://img.shields.io/badge/Claude_Cowork-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
![ChatGPT](https://img.shields.io/badge/ChatGPT-412991?style=for-the-badge&logo=openai&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)
![Copilot](https://img.shields.io/badge/GitHub_Copilot-000000?style=for-the-badge&logo=githubcopilot&logoColor=white)
![Perplexity](https://img.shields.io/badge/Perplexity-1FB8CD?style=for-the-badge&logo=perplexity&logoColor=white)

</div>

| Stage | How I work |
|:--|:--|
| 🧭 **Plan** | Turn requirements into modules, schemas and API contracts with Claude before any code exists |
| ⚡ **Build** | Cursor for fast implementation inside the real codebase, in small and reviewable steps |
| 🧪 **Verify** | Tests first where it matters, then I read every diff myself. Nothing merges unread |
| 🔎 **Research** | Perplexity and Claude for specs, standards (ISO tolerances, payment flows) and unfamiliar tech |
| 🚢 **Ship** | Branch, PR, review, merge into live client projects |

> The result: I can ramp up on an unfamiliar stack in hours (CarbonX was built in 24) without losing control of quality.

## 🛠️ Tech Stack

<div align="center">

**Languages**<br/>
<img src="https://skillicons.dev/icons?i=py,ts,js,cpp,sql&theme=dark" alt="languages" /><br/><br/>
**Backend & Data**<br/>
<img src="https://skillicons.dev/icons?i=nodejs,express,fastapi,flask,postgres,mysql,aws&theme=dark" alt="backend" /><br/><br/>
**AI / ML / CV**<br/>
<img src="https://skillicons.dev/icons?i=pytorch,tensorflow,sklearn,opencv,pandas,numpy&theme=dark" alt="ml" /><br/><br/>
**Tools**<br/>
<img src="https://skillicons.dev/icons?i=git,github,docker,vscode,linux&theme=dark" alt="tools" />

</div>

## 📊 GitHub Activity

<div align="center">

<img height="165" src="https://github-readme-stats.vercel.app/api?username=architjoke&show_icons=true&theme=tokyonight&hide_border=true&count_private=true&bg_color=0f172a&title_color=00c2a8&icon_color=00c2a8" alt="GitHub stats" />
<img height="165" src="https://github-readme-stats.vercel.app/api/top-langs/?username=architjoke&layout=compact&theme=tokyonight&hide_border=true&bg_color=0f172a&title_color=00c2a8" alt="Top languages" />

<img src="https://github-readme-activity-graph.vercel.app/graph?username=architjoke&bg_color=0f172a&color=00c2a8&line=00c2a8&point=ffffff&area=true&hide_border=true" alt="Contribution graph" width="95%" />

</div>

## 🏆 Hackathons & Recognition

<div align="center">

<img src="./assets/hackathons.svg" alt="Hackathon record: Top 50 at RIDEhack '24 and '25, Top 8% (200 of 2,600+ teams) at Unstoppable Hackathon LNMIIT, 5+ national hackathons and challenges including Amazon ML Challenge and IIT Madras" width="100%" />

</div>

<div align="center">

![Pull Shark](https://img.shields.io/badge/🦈_Pull_Shark-GitHub_Achievement-1f6feb?style=for-the-badge&labelColor=0f172a)
![NEP Saarthi](https://img.shields.io/badge/🎓_NEP_Saarthi-Campus_Ambassador-00c2a8?style=for-the-badge&labelColor=0f172a)
![Top Ranker](https://img.shields.io/badge/🥇_Top_Ranker-Algorithms_%26_Problem_Solving-00c2a8?style=for-the-badge&labelColor=0f172a)

</div>

<br/>

<div align="center">

### 📬 Let's build something

[![Email](https://img.shields.io/badge/architgupta147@gmail.com-00c2a8?style=for-the-badge&logo=gmail&logoColor=0f172a)](mailto:architgupta147@gmail.com)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,100:00c2a8&height=90&section=footer" alt="footer" />

</div>
