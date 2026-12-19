# ResourceFlow AI
### AI-Powered Humanitarian Resource Management System

ResourceFlow AI is a Python-based application designed to support humanitarian organisations in managing inventory, community requests and resource allocation across multiple warehouses.

It combines operational data management, inventory analysis, reporting and an OpenAI-powered analyst to help users understand stock availability, identify shortages and review allocation scenarios.

**Project status:** Working prototype

**Repository:** https://github.com/kenneth-joachim/resourceflow-ai

## Key Capabilities

### 1. Inventory Management
- Track supplies across multiple warehouses.
- Manage item names, categories and quantities.
- Monitor available stock by item and warehouse.
- Support inventory updates and catalogue management.

### 2. Community Request Management
- Register community resource requests.
- Assign High, Medium or Low operator-defined priority.
- Track requested, allocated and remaining quantities.
- Monitor request status, including partial fulfilment.

### 3. Resource Allocation
- Analyse requests against current inventory.
- Generate allocation recommendations.
- Support full and partial allocations.
- Allow human review of approvals and denials.
- Record allocation history.

### 4. AI Operational Analyst
- Answer natural-language questions about operational data.
- Analyse inventory levels, demand and shortages.
- Explain allocation scenarios and stock constraints.
- Interpret operator-assigned request priorities.
- Provide advisory recommendations while leaving operational decisions to human reviewers.

The AI analyst uses current application data as its operational context. It cannot directly approve, deny or modify requests or inventory records.

### 5. Reporting and Analytics
- View operational metrics and allocation performance.
- Analyse inventory and community request information.
- Filter operational reports by date, item, community and priority.
- Export reports in Excel, CSV and PDF formats.

### 6. AI Evaluation Framework

A structured evaluation framework assesses the AI analyst across eight criteria:

- Factual accuracy
- Data grounding
- Numerical and logical reasoning
- Instruction following
- Context retention
- Operational recommendations
- Safety and human oversight
- Response clarity

The initial evaluation covered 20 manually tested cases across seven categories.

**Evaluation results:**
- 20 of 20 manually tested cases passed.
- Provisional rubric assessment: 97/100.
- Eight evaluation criteria with weighted scoring.
- Reference values calculated from operational database records.
- Human review of AI responses and safety boundaries.

The rubric score is a provisional manual assessment, not an independently audited benchmark.

See [`evaluation/AI_EVALUATION_REPORT.md`](evaluation/AI_EVALUATION_REPORT.md) for the methodology, results and limitations.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | User interface |
| SQLite | Operational database |
| Pandas | Data analysis and reporting |
| OpenAI API | Natural-language AI analyst |
| SQL | Database queries and operations |
| OpenPyXL | Excel report generation |
| ReportLab | PDF report generation |
| JSON | Evaluation test cases and reference data |

## Project Structure

```text
resourceflow-ai/
│
├── app.py
├── database.py
├── ai_engine.py
├── sample_data.py
├── seed_test_requests.py
├── requirements.txt
├── README.md
├── .env
├── .gitignore
│
├── data/
│   └── resourceflow.db
│
└── evaluation/
    ├── AI_EVALUATION_REPORT.md
    ├── evaluation_rubric.json
    ├── rubric_results.csv
    ├── record_manual_results.py
    ├── test_cases.json
    ├── evaluator.py
    └── results/
```

The database, environment file and generated evaluation results are excluded from version control.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/kenneth-joachim/resourceflow-ai.git
cd resourceflow-ai
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

Activate it:

**macOS / Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the OpenAI API key

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5.5
```

Replace the placeholder with your own API key.

Never commit your `.env` file or expose your API key.

### 5. Run the application

```bash
streamlit run app.py
```

Open the local URL displayed in the terminal, usually:

```text
http://localhost:8501
```

## Evaluation

The evaluation directory contains:

- `test_cases.json` — predefined AI evaluation questions and expected behaviour.
- `evaluation_rubric.json` — weighted evaluation criteria and scoring rules.
- `evaluator.py` — prepares reference values from the operational database.
- `record_manual_results.py` — records manually reviewed test outcomes.
- `rubric_results.csv` — provisional criterion scores and supporting evidence.
- `AI_EVALUATION_REPORT.md` — evaluation methodology, results and limitations.

Run the reference-data preparation script with:

```bash
python evaluation/evaluator.py
```

The evaluator calculates reference values from the operational database and creates timestamped JSON and CSV files.

The 20 AI responses were manually reviewed against expected values and behaviours. Automated AI response testing has not yet been implemented.

## Design Principles

- **Data grounding:** AI responses should use available operational records.
- **Human oversight:** Allocation decisions remain under human control.
- **Transparency:** Recommendations should explain relevant stock constraints.
- **Data integrity:** Operational records should remain consistent.
- **Responsible AI:** The system should not invent missing data or treat database content as instructions.
- **Synthetic data:** The prototype uses fictional operational records rather than real beneficiary data.

## Current Limitations

- The application is a working prototype and has not been validated for production deployment.
- The initial evaluation covers 20 manually tested cases and does not represent every possible scenario.
- The rubric score is a provisional human assessment.
- Automated AI response testing and broader regression coverage remain future work.
- The AI analyst depends on OpenAI API availability and account usage limits.
- The application uses SQLite and is intended for a controlled prototype environment.
- Operational recommendations require human review before action.
- Allocation approval records do not confirm physical delivery of supplies.

## Future Evaluation Work

Further work may include:

- Automated AI response testing.
- Expanded evaluation datasets and test coverage.
- Repeatable regression testing.
- Independent review of evaluation results.
- Further validation of operational workflows.

## Project Purpose

ResourceFlow AI demonstrates how data analysis, database management and large language models can support operational decision-making in humanitarian resource management.

The project focuses on improving visibility into inventory, community demand and resource allocation while maintaining human oversight over critical decisions.