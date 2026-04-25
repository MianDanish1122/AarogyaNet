# AarogyaNet — Multi-Agent Healthcare Intelligence System

**Building Agentic Healthcare Maps for 1.4 Billion Lives**

AarogyaNet is a Reasoning Layer for Indian healthcare that navigates 10,000 messy, unstructured medical facility reports to find hidden life-saving capabilities and reduce Discovery-to-Care time.

## 🚀 Features

- **Massive Unstructured Extraction**: Processes free-form text from 10k Indian facility records (equipment logs, 24/7 availability claims, staff specialties).
- **Multi-Attribute Reasoning**: AI-powered search for complex queries (e.g., "Find the nearest facility in rural Bihar that can perform an emergency appendectomy").
- **The Trust Scorer**: Detects contradictions in self-reported data and assigns trust scores to facilities.
- **Dynamic Crisis Mapping**: Visual dashboard overlaying agent findings onto a map of India to highlight high-risk medical deserts by PIN code.
- **Multi-Agent Pipeline**: 
  - 🧹 **Data Cleaning Agent**: Cleans and normalizes records, handles missing values.
  - 📈 **Prediction Agent**: Predicts bed availability, patient load, and emergency rush.
  - 🗺️ **Routing Agent**: Suggests the BEST hospital based on distance, capability, and availability.
  - 🚨 **Alert Agent**: Generates real-time alerts for full hospitals, doctor shortages, or equipment gaps.

## 🛠️ Technology Stack

- **Backend**: Python, Flask, Pandas, NumPy, scikit-learn
- **Frontend**: HTML5, Vanilla JavaScript, CSS3 (Glassmorphism UI), Leaflet.js (Interactive Maps), Chart.js
- **Data Integration**: Designed to be integrated with Databricks Data Intelligence Platform and MLflow 3 for agentic traceability.

## 📦 Project Structure

```
Multi_Agent_Health_care/
├── app.py                          # Flask entry point
├── config.py                       # Configuration constants
├── requirements.txt                # Python dependencies
├── agents/                         # AI Agents
│   ├── data_cleaning_agent.py      
│   ├── prediction_agent.py         
│   ├── routing_agent.py            
│   └── alert_agent.py              
├── core/                           # Intelligence Core
│   ├── trust_scorer.py             
│   ├── desert_analyzer.py          
│   └── search_engine.py            
├── api/                            # REST API Endpoints
│   └── routes.py                   
├── static/                         # Frontend Dashboard
│   ├── index.html                  
│   ├── css/style.css               
│   └── js/                         
│       ├── app.js                  
├── databricks/                     # Databricks Notebooks for Production
│   ├── 01_data_ingestion.py
│   ├── 02_agent_pipeline.py
│   └── 03_vector_search.py
└── VF_Hackathon_Dataset_India_Large.xlsx - *.csv  # Dataset
```

## ⚙️ How to Run Locally

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**:
   ```bash
   python app.py
   ```

3. **Access the Dashboard**:
   Open `http://localhost:5000` in your web browser.

## ☁️ Databricks Deployment

To deploy this solution on Databricks Free Edition:
1. Upload the dataset to DBFS.
2. Import the notebooks from the `databricks/` folder into your workspace.
3. Run `01_data_ingestion.py` to populate Unity Catalog.
4. Run `02_agent_pipeline.py` to execute the agents with MLflow observability.
5. Run `03_vector_search.py` to create a Mosaic AI Vector Search index for fast retrieval.

## 🤝 Evaluation Criteria Addressed
- **Discovery and Verification**: Addressed via Trust Scorer and contradiction detection.
- **Social Impact and Utility**: Addressed via Medical Desert mapping and real-time alerts.
- **User Experience and Transparency**: Addressed via the agent chat interface with Chain-of-Thought reasoning visibility.
