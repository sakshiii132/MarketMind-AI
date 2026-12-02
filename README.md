# 🧠 MarketMind AI
### AI-Powered Business Intelligence & Multi-Agent Analytics Platform

<p align="center">
  <img src="https://img.shields.io/badge/MarketMind-AI-7C3AED?style=for-the-badge&logo=probot&logoColor=white"/>
  <img src="https://img.shields.io/badge/Status-Under%20Development-orange?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Backend-NEXUS%203.6.0-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black"/>
  <img src="https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white"/>
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white"/>
  <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white"/>
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white"/>
  <img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white"/>
</p>

---

An intelligent analytics platform designed to transform raw business data into actionable insights, predictions, and data-driven decisions.

**Project Status:** 🚧 Actively Under Development

---

## 📌 Table of Contents

1. [Overview](#-overview)
2. [Vision & Objectives](#-vision--objectives)
3. [Planned Platform Modules](#-planned-platform-modules)
4. [Current Development Progress](#-current-development-progress)
5. [Technology Stack](#-technology-stack)
6. [Proposed Multi-Agent Architecture](#-proposed-multi-agent-architecture)
7. [Project Structure](#-project-structure)
8. [Running the Project Locally](#-running-the-project-locally)
9. [Development Roadmap](#-development-roadmap)
10. [Project Philosophy](#-project-philosophy)
11. [Current Status](#-current-status)

---

## 🌐 Overview

**MarketMind AI** is an AI-powered Business Intelligence platform designed to help businesses analyze their data, identify patterns, understand performance, predict future outcomes, and make informed decisions.

The goal is to bring traditional data analytics, machine learning, Generative AI, and Agentic AI capabilities together in one integrated platform.

Instead of relying on multiple disconnected tools for data preparation, visualization, forecasting, and business analysis, MarketMind AI aims to provide a unified environment where users can upload datasets, explore insights, interact with AI-powered analytical agents, and generate actionable recommendations.

The platform is being developed with a modular architecture, allowing different analytical and intelligent components to work together.

**Important:** MarketMind AI is currently under active development. Some modules are functional, some are being improved, and others are planned for future implementation.

---

## 🎯 Vision & Objectives

The primary objectives of MarketMind AI are to:

- Simplify business data analysis.
- Automate data quality assessment and preparation.
- Generate meaningful insights from uploaded datasets.
- Provide interactive data visualizations.
- Apply machine learning for predictive analytics.
- Introduce AI-powered business intelligence.
- Build specialized AI agents for analytical tasks.
- Support business decision-making through recommendations.
- Monitor business metrics and detect unusual patterns.
- Bring analytics and intelligent automation into one platform.

---

## 🧩 Planned Platform Modules

MarketMind AI is being designed around the following modules:

| Module | Purpose | Development Status |
|---|---|---|
| Overview | Central analytics dashboard | In development |
| Data Analysis | Dataset profiling and statistical analysis | Partially implemented |
| Visualizations | Interactive charts and graphical analysis | In development |
| AI Assistant | Natural-language interaction with business data | Planned |
| AI Agents | Specialized autonomous analytical agents | Planned |
| Forecasting | Predict future business metrics | Planned |
| Customer Intelligence | Customer segmentation and behavior analysis | Planned |
| Decision Intelligence | Data-driven business recommendations | Planned |
| Workflow Automation | Automate repetitive analytical workflows | Planned |
| What-if Simulator | Evaluate hypothetical business scenarios | Planned |
| Recommendations | Generate actionable suggestions | Planned |
| Alerts & Monitoring | Monitor metrics and identify anomalies | Partially implemented |
| Data Sources | Manage data inputs and sources | Planned |
| Reports | Generate analytical reports | Planned |
| Activity History | Track analytical activities | Planned |
| Security Center | Access control and security management | Planned |
| Model Comparison | Compare machine learning models | Planned |
| Integrations | Connect external platforms and services | Planned |
| Settings | Platform configuration | Planned |

*Statuses represent the current development roadmap, not a claim that every module is production-ready.*

---

## ⚙️ Current Development Progress

### 1. NEXUS — Analytics Backend

<details>
<summary><strong>View NEXUS Backend Capabilities</strong></summary>

NEXUS is the core analytics backend currently being developed for MarketMind AI.

Implemented capabilities include:

- FastAPI-based backend.
- Dataset upload and validation.
- CSV and Excel data processing.
- Dataset profiling.
- Numerical and categorical analysis.
- Statistical summaries.
- Data quality assessment.
- Correlation analysis.
- Automated analytical insights.
- Visualization-related analytical processing.
- Anomaly detection using statistical techniques.
- Cleaning recommendation and application endpoints.
- API health monitoring.
- API key-based request authentication.

The backend is currently running through Docker.

**Current backend version: 3.6.0**

</details>

### 2. Data Analysis Engine

The platform includes an analytical processing layer designed to examine uploaded datasets.

Current development includes:

- Dataset structure analysis.
- Numerical column identification.
- Data type inspection.
- Statistical summaries.
- Missing-value assessment.
- Correlation analysis.
- Data quality indicators.
- Analytical insight generation.

### 3. Data Cleaning Engine

A major focus of ongoing development is building a universal, dataset-independent data cleaning engine.

The intended system will dynamically inspect any uploaded structured dataset rather than relying on predefined column names or a specific dataset.

Planned capabilities include:

- Missing-value detection and treatment.
- Duplicate detection and handling.
- Data type correction.
- Numeric and percentage normalization.
- Text standardization.
- Invalid-value detection.
- Outlier identification.
- Date and time normalization.
- Data integrity validation.
- User-approved cleaning transformations.

**Intended workflow:**

```text
       Upload Dataset
             |
             v
     Analyze Structure
             |
             v
      Assess Data Quality
             |
             v
   Identify Potential Problems
             |
             v
 Generate Cleaning Recommendations
             |
             v
    User Approval / Rejection
             |
             v
    Apply Transformations
             |
             v
     Validate Cleaned Data
             |
             v
       Generate ZIP
             |
             v
   Cleaned CSV + Cleaning Report
```

The workflow:

1. Upload a dataset.
2. Analyze its structure and quality.
3. Identify potential problems.
4. Generate cleaning recommendations.
5. Allow users to approve or reject transformations.
6. Apply approved transformations.
7. Validate the cleaned dataset.
8. Download the cleaned CSV and cleaning report in a ZIP archive.

**Current status:** The cleaning preview and ZIP-generation workflow exist, but universal cleaning, transformation accuracy, and before-and-after validation are still being improved and tested.

### 4. Anomaly Detection

The NEXUS backend includes statistical anomaly detection capabilities.

Current methods include:

- Interquartile Range (IQR).
- Consecutive-period business metric drop detection.

The objective is to identify unusual observations that may require further investigation.

### 5. Docker-Based Backend

The NEXUS backend has been containerized using Docker.

Current setup includes:

- Python-based Docker image.
- Dependency installation through requirements.txt.
- Containerized FastAPI application.
- Backend port mapping.
- Environment-based API configuration.
- Health endpoint verification.

The NEXUS 3.6.0 backend has been successfully built and tested for health.

---

## 🛠️ Technology Stack

The following technologies form the current implementation and planned development roadmap.

### Current Implementation

**Programming and Backend**

<p align="left">
  <img src="https://skillicons.dev/icons?i=python,fastapi" />
</p>

**Data Analytics**

<p align="left">
  <img src="https://skillicons.dev/icons?i=py" />
  <img src="https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white"/>
  <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white"/>
</p>

**Frontend Development**

<p align="left">
  <img src="https://skillicons.dev/icons?i=react,js,vite"/>
</p>

**DevOps and Version Control**

<p align="left">
  <img src="https://skillicons.dev/icons?i=docker,git,github"/>
</p>

| Technology | Purpose |
|---|---|
| Python | Backend and analytical programming |
| FastAPI | Backend API development |
| Pandas | Data processing and manipulation |
| NumPy | Numerical computation |
| React.js | Frontend development |
| JavaScript | Frontend application logic |
| Vite | Frontend development and build tooling |
| Docker | Backend containerization |
| Git & GitHub | Version control and source management |

### Planned Technologies & Integrations

**Machine Learning and Deep Learning**

<p align="left">
  <img src="https://skillicons.dev/icons?i=sklearn,pytorch"/>
</p>

**Generative AI and Agentic AI**

<p align="left">
  <img src="https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=chainlink&logoColor=white"/>
  <img src="https://img.shields.io/badge/LangGraph-Agent%20Workflows-2563EB?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Hugging%20Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black"/>
  <img src="https://img.shields.io/badge/Local%20LLMs-Private%20AI-6B46C1?style=for-the-badge"/>
</p>

**Database and Storage**

<p align="left">
  <img src="https://skillicons.dev/icons?i=postgres"/>
  <img src="https://img.shields.io/badge/SQLAlchemy-Database%20ORM-D71F00?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Vector%20Databases-Semantic%20Search-7C3AED?style=for-the-badge"/>
</p>

**Visualization, Cloud and MLOps**

<p align="left">
  <img src="https://skillicons.dev/icons?i=aws"/>
  <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white"/>
  <img src="https://img.shields.io/badge/MLflow-0194E2?style=for-the-badge&logo=mlflow&logoColor=white"/>
  <img src="https://img.shields.io/badge/Pydantic-Validation-E92063?style=for-the-badge&logo=pydantic&logoColor=white"/>
</p>

| Technology | Intended Purpose |
|---|---|
| Scikit-learn | Machine learning algorithms |
| PyTorch | Deep learning |
| Plotly | Interactive data visualizations |
| PostgreSQL | Structured data storage |
| SQLAlchemy | Database interaction |
| LangChain | LLM application development |
| LangGraph | Stateful agent workflows |
| Hugging Face | Pretrained models and NLP |
| Local LLMs | Private AI-powered analytical assistance |
| Vector Databases | Semantic search and retrieval |
| Pydantic | Data validation and structured outputs |
| FastAPI | Model and AI service integration |
| AWS | Cloud infrastructure and deployment |
| MLflow | Experiment tracking and model management |

*Planned technologies will be integrated as the corresponding modules are developed. Their inclusion does not imply that they are already integrated.*

---

## 🤖 Proposed Multi-Agent Architecture

One of the long-term goals is to develop a multi-agent architecture in which specialized agents collaborate to complete analytical tasks.

### Proposed AI Agent Ecosystem

<details>
<summary><strong>Explore the five proposed agents</strong></summary>

| Agent | Intended Responsibility |
|---|---|
| NEXUS | Core analytics and data processing |
| ORACLE | Analytical reasoning and business intelligence |
| SENTINEL | Monitoring and anomaly detection |
| SCRIBE | Reports and analytical summaries |
| SUPERVISOR | Agent coordination and task management |

</details>

### Conceptual Architecture

```text
                 USER
                   |
                   v
             SUPERVISOR
           Agent Coordinator
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
     NEXUS       ORACLE     SENTINEL
   Analytics    Business    Monitoring
   & Data       Reasoning   & Anomalies
       |           |           |
       +-----------+-----------+
                   |
                   v
                 SCRIBE
            Reports & Insights
                   |
                   v
           BUSINESS OUTPUT
       Insights / Predictions /
          Recommendations
```

The goal is to enable coordinated workflows where different agents handle specialized responsibilities instead of relying on a single general-purpose AI component.

**Status:** The multi-agent architecture is part of the development roadmap and is not yet fully operational.

---

## 📁 Project Structure

The repository is being organized into modular frontend and backend components.

```text
MarketMind-AI/
│
├── agents/
│   └── nexus/
│       ├── main.py
│       ├── cleaning.py
│       ├── requirements.txt
│       └── Dockerfile
│
├── frontend/
│   └── src/
│       ├── pages/
│       ├── services/
│       └── components/
│
├── .github/
│   └── workflows/
│
├── .gitignore
│
└── README.md
```

*This is a high-level representation; the project structure may evolve during development.*

---

## 🚀 Running the Project Locally

### Backend — Docker

From the project root:

**1. Build Docker Image**

```bash
docker build -t marketmind-nexus-local agents/nexus
```

**2. Run the Backend**

```bash
docker run --rm \
  --name marketmind-nexus \
  -p 127.0.0.1:8001:8000 \
  --env-file .env \
  marketmind-nexus-local
```

**3. Verify Backend Health**

```bash
curl http://localhost:8001/health
```

### Frontend

**1. Navigate to the frontend directory**

```bash
cd frontend
```

**2. Install Dependencies**

```bash
npm install
```

**3. Start Development Server**

```bash
npm run dev
```

**4. Open in Browser**

```text
http://localhost:5173/
```

**Configuration:** Create the required environment configuration locally. Do not commit API keys, passwords, or other secrets to GitHub.

---

## 🗺️ Development Roadmap

The development roadmap is divided into the following phases.

### Completed

- [x] Initial project architecture.
- [x] NEXUS FastAPI backend.
- [x] CSV and Excel upload processing.
- [x] Initial dataset profiling and analysis.
- [x] Statistical analysis and correlation processing.
- [x] Initial anomaly detection.
- [x] Cleaning preview and application endpoints.
- [x] Docker-based backend setup.
- [x] NEXUS backend version 3.6.0 health verification.

### In Progress / Planned

- [ ] Complete universal data cleaning engine.
- [ ] Reliable missing-value treatment and type correction.
- [ ] User-controlled cleaning recommendations and approvals.
- [ ] Complete before-and-after data validation.
- [ ] Fully integrated frontend and backend workflows.
- [ ] Interactive visualization module.
- [ ] AI Assistant with natural-language data interaction.
- [ ] Multi-agent orchestration.
- [ ] Machine learning forecasting.
- [ ] Customer and decision intelligence.
- [ ] Automated business recommendations.
- [ ] Workflow automation.
- [ ] Authentication and role-based access control.
- [ ] Database integration.
- [ ] Cloud deployment and production monitoring.

---

## 💡 Project Philosophy

MarketMind AI is being developed around three core principles:

### 1. Data First

Reliable business intelligence begins with reliable data. Data validation, quality assessment, and preparation are essential foundations.

### 2. Intelligence Beyond Dashboards

The goal is not simply to display charts and statistics, but to build a system capable of interpreting business data and helping users understand what is happening and why.

### 3. Actionable Decision-Making

The long-term vision is to move beyond descriptive analytics toward predictive and prescriptive intelligence, where AI-assisted systems can help businesses evaluate opportunities, identify risks, and make informed decisions.

---

## 📊 Current Status

MarketMind AI is an ongoing personal development project.

The initial backend foundation, analytical processing capabilities, and Docker setup have been established. The project is currently focused on improving data preparation and cleaning reliability while progressively developing its broader AI-powered business intelligence architecture.

The final goal is to create a modular, intelligent analytics platform that can work with diverse datasets and support the complete journey from raw business data to actionable decisions.

<sub>🚧 Work in Progress — More intelligent capabilities are being developed.</sub>

---

## 👩‍💻 Author

**Sakshi Parab**

GitHub: [@sakshiii132](https://github.com/sakshiii132)

**Repository:** [MarketMind-AI](https://github.com/sakshiii132/MarketMind-AI)

---

<p align="center">
  <strong>MarketMind AI</strong>
  <br>
  Transforming Business Data into Intelligence.
  <br><br>
  ⭐ If you find this project interesting, consider giving the repository a star!
</p>
